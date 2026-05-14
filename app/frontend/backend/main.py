"""
FastAPI Backend for H5 Chat Assistant & App Manager
Integrates with Dify Chat API to generate interactive H5 pages.

Usage:
  1. Install dependencies: pip install -r requirements.txt
  2. Set environment variables:
     - DIFY_API_KEY: Your Dify API Key
     - DIFY_BASE_URL: Dify API base URL (default: https://api.dify.ai/v1)
  3. Run: uvicorn main:app --reload --port 8000
"""

import os
import json
import uuid
import re
from datetime import datetime
from pathlib import Path
from typing import Optional

import httpx
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import HTMLResponse, StreamingResponse, JSONResponse
from pydantic import BaseModel

app = FastAPI(title="H5 Chat Assistant API", version="1.0.0")

# CORS configuration
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Configuration
DIFY_API_KEY = os.getenv("DIFY_API_KEY", "xxx")
DIFY_BASE_URL = os.getenv("DIFY_BASE_URL", "https://api.dify.ai/v1")

# Storage directory for generated HTML files
GENERATED_DIR = Path("generated_apps")
GENERATED_DIR.mkdir(exist_ok=True)

# Persistent storage file for app metadata
APPS_DB_FILE = Path("generated_apps/apps_db.json")


def load_apps_store() -> dict[str, dict]:
    """Load apps metadata from local JSON file."""
    if APPS_DB_FILE.exists():
        try:
            data = json.loads(APPS_DB_FILE.read_text(encoding="utf-8"))
            if isinstance(data, dict):
                return data
        except (json.JSONDecodeError, IOError):
            pass
    return {}


def save_apps_store():
    """Persist apps metadata to local JSON file."""
    try:
        APPS_DB_FILE.write_text(
            json.dumps(apps_store, ensure_ascii=False, indent=2),
            encoding="utf-8",
        )
    except IOError as e:
        print(f"Warning: Failed to save apps_db.json: {e}")


# Load persisted app data on startup
apps_store: dict[str, dict] = load_apps_store()


class FileItem(BaseModel):
    """File attachment for chat messages."""
    type: str = "image"
    transfer_method: str = "remote_url"
    url: Optional[str] = None
    upload_file_id: Optional[str] = None


class ChatRequest(BaseModel):
    """Chat request matching Dify API specification."""
    message: str
    conversation_id: Optional[str] = ""
    user: str = "default-user"
    inputs: Optional[dict] = {}
    files: Optional[list[FileItem]] = []
    response_mode: Optional[str] = "blocking"


class AppInfo(BaseModel):
    id: str
    name: str
    description: str
    created_at: str
    html_path: str


def extract_html_from_response(text: str) -> Optional[str]:
    """Extract HTML code from AI response."""
    patterns = [
        r"```html\s*\n([\s\S]*?)\n```",
        r"```htm\s*\n([\s\S]*?)\n```",
        r"(<!DOCTYPE html>[\s\S]*?</html>)",
        r"(<html[\s\S]*?</html>)",
    ]
    for pattern in patterns:
        match = re.search(pattern, text, re.IGNORECASE)
        if match:
            return match.group(1)
    return None


def extract_app_name(text: str, message: str) -> str:
    """Extract a meaningful app name from the response or message."""
    if len(message) <= 30:
        return message
    return message[:30] + "..."


def build_dify_payload(request: ChatRequest, mode: str) -> dict:
    """Build the Dify API request payload according to official API spec."""
    payload = {
        "inputs": request.inputs or {},
        "query": request.message,
        "response_mode": mode,
        "user": request.user,
        "conversation_id": request.conversation_id or "",
    }

    # Add files if provided
    if request.files:
        payload["files"] = []
        for file_item in request.files:
            file_data = {
                "type": file_item.type,
                "transfer_method": file_item.transfer_method,
            }
            if file_item.transfer_method == "remote_url" and file_item.url:
                file_data["url"] = file_item.url
            elif file_item.transfer_method == "local_file" and file_item.upload_file_id:
                file_data["upload_file_id"] = file_item.upload_file_id
            payload["files"].append(file_data)

    return payload


def save_app_from_html(html_content: str, message: str, full_answer: str) -> dict:
    """Save extracted HTML as an app and persist metadata to local file."""
    app_id = str(uuid.uuid4())[:8]
    app_name = extract_app_name(full_answer, message)
    filename = f"{app_id}.html"
    filepath = GENERATED_DIR / filename

    filepath.write_text(html_content, encoding="utf-8")

    app_data = {
        "id": app_id,
        "name": app_name,
        "description": message,
        "created_at": datetime.now().isoformat(),
        "html_path": f"/api/apps/{app_id}/preview",
    }
    apps_store[app_id] = app_data
    save_apps_store()  # Persist to local file
    return app_data


@app.get("/")
async def root():
    return {"message": "H5 Chat Assistant API is running"}




@app.post("/api/chat/debug")
async def chat_debug(request: ChatRequest):
    """Debug endpoint to see what request body is received."""
    return {
        "received": request.model_dump(),
        "message_type": type(request.message).__name__,
        "message_repr": repr(request.message),
    }


@app.post("/api/chat")
async def chat(request: ChatRequest):
    """
    Send message to Dify chat API (blocking mode).

    Returns the full Dify response including:
    - event: "message" or "workflow_paused"
    - message_id, conversation_id, answer
    - metadata (usage, retriever_resources)
    - app_info (if HTML was extracted and saved)

    When Advanced Chat pauses due to Human-in-the-Loop,
    event becomes "workflow_paused" with paused_nodes and reasons.
    """
    headers = {
        "Authorization": f"Bearer {DIFY_API_KEY}",
        "Content-Type": "application/json",
    }

    payload = build_dify_payload(request, mode="blocking")

    async with httpx.AsyncClient(timeout=120.0) as client:
        try:
            response = await client.post(
                f"{DIFY_BASE_URL}/chat-messages",
                headers=headers,
                json=payload,
            )
            response.raise_for_status()
            data = response.json()

            # Extract core fields from Dify response
            event = data.get("event", "message")
            answer = data.get("answer", "")
            conversation_id = data.get("conversation_id", "")
            message_id = data.get("message_id", "")
            task_id = data.get("task_id", "")
            created_at = data.get("created_at", 0)

            # Extract metadata
            metadata = data.get("metadata", {})
            usage = metadata.get("usage", {})
            retriever_resources = metadata.get("retriever_resources", [])

            # Check if response contains HTML code and save as app
            html_content = extract_html_from_response(answer)
            app_info = None
            if html_content:
                app_info = save_app_from_html(html_content, request.message, answer)

            # Build response matching Dify structure
            result = {
                "event": event,
                "task_id": task_id,
                "message_id": message_id,
                "conversation_id": conversation_id,
                "mode": data.get("mode", "chat"),
                "answer": answer,
                "metadata": {
                    "usage": usage,
                    "retriever_resources": retriever_resources,
                },
                "created_at": created_at,
                "app_info": app_info,
            }

            # Handle workflow_paused event (Human-in-the-Loop)
            if event == "workflow_paused":
                result["workflow_run_id"] = data.get("workflow_run_id", "")
                result["data"] = {
                    "paused_nodes": data.get("data", {}).get("paused_nodes", []),
                    "reasons": data.get("data", {}).get("reasons", []),
                }

            return result

        except httpx.HTTPStatusError as e:
            raise HTTPException(
                status_code=e.response.status_code,
                detail=f"Dify API error: {e.response.text}",
            )
        except httpx.RequestError as e:
            raise HTTPException(
                status_code=500,
                detail=f"Request error: {str(e)}",
            )


@app.post("/api/chat/stream")
async def chat_stream(request: ChatRequest):
    """
    Send message to Dify chat API with streaming response (SSE).

    Streams events including:
    - message: incremental answer chunks
    - message_end: final event with metadata and app_info
    - workflow_paused: Human-in-the-Loop pause event
    - agent_message: agent mode message chunks
    - agent_thought: agent reasoning process
    - message_file: file generated during conversation
    - error: error event
    """
    headers = {
        "Authorization": f"Bearer {DIFY_API_KEY}",
        "Content-Type": "application/json",
    }

    payload = build_dify_payload(request, mode="streaming")

    async def event_generator():
        full_answer = ""
        conversation_id = ""
        message_id = ""

        async with httpx.AsyncClient(timeout=120.0) as client:
            try:
                async with client.stream(
                    "POST",
                    f"{DIFY_BASE_URL}/chat-messages",
                    headers=headers,
                    json=payload,
                ) as response:
                    response.raise_for_status()
                    async for line in response.aiter_lines():
                        if not line.startswith("data: "):
                            continue

                        try:
                            data = json.loads(line[6:])
                            event = data.get("event", "")

                            if event == "message":
                                # Incremental text chunk
                                answer_chunk = data.get("answer", "")
                                full_answer += answer_chunk
                                conversation_id = data.get("conversation_id", conversation_id)
                                message_id = data.get("message_id", message_id)
                                yield f"data: {json.dumps({'event': 'message', 'answer': answer_chunk, 'conversation_id': conversation_id, 'message_id': message_id, 'task_id': data.get('task_id', ''), 'created_at': data.get('created_at', 0)})}\n\n"

                            elif event == "agent_message":
                                # Agent mode message chunk
                                answer_chunk = data.get("answer", "")
                                full_answer += answer_chunk
                                conversation_id = data.get("conversation_id", conversation_id)
                                message_id = data.get("message_id", message_id)
                                yield f"data: {json.dumps({'event': 'agent_message', 'answer': answer_chunk, 'conversation_id': conversation_id, 'message_id': message_id, 'task_id': data.get('task_id', '')})}\n\n"

                            elif event == "agent_thought":
                                # Agent reasoning process
                                yield f"data: {json.dumps({'event': 'agent_thought', 'id': data.get('id', ''), 'thought': data.get('thought', ''), 'observation': data.get('observation', ''), 'tool': data.get('tool', ''), 'tool_input': data.get('tool_input', ''), 'message_files': data.get('message_files', [])})}\n\n"

                            elif event == "message_file":
                                # File generated during conversation
                                yield f"data: {json.dumps({'event': 'message_file', 'id': data.get('id', ''), 'type': data.get('type', ''), 'belongs_to': data.get('belongs_to', ''), 'url': data.get('url', '')})}\n\n"

                            elif event == "message_end":
                                # Final event with metadata
                                metadata = data.get("metadata", {})
                                usage = metadata.get("usage", {})
                                retriever_resources = metadata.get("retriever_resources", [])

                                # Check for HTML in full response
                                html_content = extract_html_from_response(full_answer)
                                app_info = None
                                if html_content:
                                    app_info = save_app_from_html(
                                        html_content, request.message, full_answer
                                    )

                                yield f"data: {json.dumps({'event': 'message_end', 'conversation_id': conversation_id, 'message_id': message_id, 'metadata': {'usage': usage, 'retriever_resources': retriever_resources}, 'app_info': app_info})}\n\n"

                            elif event == "workflow_paused":
                                # Human-in-the-Loop pause event
                                yield f"data: {json.dumps({'event': 'workflow_paused', 'conversation_id': data.get('conversation_id', ''), 'message_id': data.get('message_id', ''), 'workflow_run_id': data.get('workflow_run_id', ''), 'data': {'paused_nodes': data.get('data', {}).get('paused_nodes', []), 'reasons': data.get('data', {}).get('reasons', [])}})}\n\n"

                            elif event == "tts_message":
                                # TTS audio stream chunk
                                yield f"data: {json.dumps({'event': 'tts_message', 'audio': data.get('audio', ''), 'task_id': data.get('task_id', ''), 'message_id': data.get('message_id', '')})}\n\n"

                            elif event == "tts_message_end":
                                # TTS audio stream end
                                yield f"data: {json.dumps({'event': 'tts_message_end', 'audio': '', 'task_id': data.get('task_id', ''), 'message_id': data.get('message_id', '')})}\n\n"

                            elif event == "error":
                                yield f"data: {json.dumps({'event': 'error', 'status': data.get('status', 500), 'code': data.get('code', ''), 'message': data.get('message', 'Unknown error')})}\n\n"

                            elif event == "ping":
                                yield f"data: {json.dumps({'event': 'ping'})}\n\n"

                        except json.JSONDecodeError:
                            continue

            except httpx.HTTPStatusError as e:
                yield f"data: {json.dumps({'event': 'error', 'status': e.response.status_code, 'code': 'http_error', 'message': e.response.text})}\n\n"
            except Exception as e:
                yield f"data: {json.dumps({'event': 'error', 'status': 500, 'code': 'internal_error', 'message': str(e)})}\n\n"

    return StreamingResponse(
        event_generator(),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "Connection": "keep-alive",
            "X-Accel-Buffering": "no",
        },
    )


@app.post("/api/files/upload")
async def upload_file(user: str = "default-user"):
    """
    Upload a file to Dify for use in chat messages.
    Files are uploaded with transfer_method: local_file.

    Note: In production, accept multipart/form-data and forward to Dify.
    This is a placeholder endpoint showing the expected interface.
    """
    # In a real implementation, you would:
    # 1. Accept the file via multipart/form-data
    # 2. Forward it to Dify's /files/upload endpoint
    # 3. Return the upload_file_id for use in chat messages
    raise HTTPException(
        status_code=501,
        detail="File upload endpoint - implement with multipart/form-data handling. "
               "Forward files to Dify /files/upload endpoint to get upload_file_id.",
    )


@app.post("/api/conversations/{conversation_id}/messages/{message_id}/feedbacks")
async def message_feedback(
    conversation_id: str,
    message_id: str,
    rating: str = "like",
    user: str = "default-user",
):
    """
    Submit feedback (like/dislike) for a message.
    Forwards to Dify's message feedback API.
    """
    headers = {
        "Authorization": f"Bearer {DIFY_API_KEY}",
        "Content-Type": "application/json",
    }

    payload = {
        "rating": rating,
        "user": user,
    }

    async with httpx.AsyncClient(timeout=30.0) as client:
        try:
            response = await client.post(
                f"{DIFY_BASE_URL}/messages/{message_id}/feedbacks",
                headers=headers,
                json=payload,
            )
            response.raise_for_status()
            return response.json()
        except httpx.HTTPStatusError as e:
            raise HTTPException(
                status_code=e.response.status_code,
                detail=f"Dify API error: {e.response.text}",
            )
        except httpx.RequestError as e:
            raise HTTPException(
                status_code=500,
                detail=f"Request error: {str(e)}",
            )


@app.get("/api/conversations")
async def list_conversations(
    user: str = "default-user",
    last_id: Optional[str] = None,
    limit: int = 20,
):
    """
    Get conversation list from Dify.
    Supports pagination via last_id and limit.
    """
    headers = {
        "Authorization": f"Bearer {DIFY_API_KEY}",
    }

    params = {
        "user": user,
        "limit": limit,
    }
    if last_id:
        params["last_id"] = last_id

    async with httpx.AsyncClient(timeout=30.0) as client:
        try:
            response = await client.get(
                f"{DIFY_BASE_URL}/conversations",
                headers=headers,
                params=params,
            )
            response.raise_for_status()
            return response.json()
        except httpx.HTTPStatusError as e:
            raise HTTPException(
                status_code=e.response.status_code,
                detail=f"Dify API error: {e.response.text}",
            )
        except httpx.RequestError as e:
            raise HTTPException(
                status_code=500,
                detail=f"Request error: {str(e)}",
            )


@app.get("/api/conversations/{conversation_id}/messages")
async def get_conversation_messages(
    conversation_id: str,
    user: str = "default-user",
    first_id: Optional[str] = None,
    limit: int = 20,
):
    """
    Get message history for a specific conversation from Dify.
    Supports pagination via first_id and limit.
    """
    headers = {
        "Authorization": f"Bearer {DIFY_API_KEY}",
    }

    params = {
        "user": user,
        "conversation_id": conversation_id,
        "limit": limit,
    }
    if first_id:
        params["first_id"] = first_id

    async with httpx.AsyncClient(timeout=30.0) as client:
        try:
            response = await client.get(
                f"{DIFY_BASE_URL}/messages",
                headers=headers,
                params=params,
            )
            response.raise_for_status()
            return response.json()
        except httpx.HTTPStatusError as e:
            raise HTTPException(
                status_code=e.response.status_code,
                detail=f"Dify API error: {e.response.text}",
            )
        except httpx.RequestError as e:
            raise HTTPException(
                status_code=500,
                detail=f"Request error: {str(e)}",
            )


@app.delete("/api/conversations/{conversation_id}")
async def delete_conversation(
    conversation_id: str,
    user: str = "default-user",
):
    """Delete a conversation from Dify."""
    headers = {
        "Authorization": f"Bearer {DIFY_API_KEY}",
        "Content-Type": "application/json",
    }

    payload = {"user": user}

    async with httpx.AsyncClient(timeout=30.0) as client:
        try:
            response = await client.delete(
                f"{DIFY_BASE_URL}/conversations/{conversation_id}",
                headers=headers,
                json=payload,
            )
            response.raise_for_status()
            return {"message": "Conversation deleted successfully"}
        except httpx.HTTPStatusError as e:
            raise HTTPException(
                status_code=e.response.status_code,
                detail=f"Dify API error: {e.response.text}",
            )
        except httpx.RequestError as e:
            raise HTTPException(
                status_code=500,
                detail=f"Request error: {str(e)}",
            )


@app.post("/api/conversations/{conversation_id}/name")
async def rename_conversation(
    conversation_id: str,
    name: str = "",
    auto_generate: bool = False,
    user: str = "default-user",
):
    """Rename a conversation or auto-generate a name."""
    headers = {
        "Authorization": f"Bearer {DIFY_API_KEY}",
        "Content-Type": "application/json",
    }

    payload = {
        "name": name,
        "auto_generate": auto_generate,
        "user": user,
    }

    async with httpx.AsyncClient(timeout=30.0) as client:
        try:
            response = await client.post(
                f"{DIFY_BASE_URL}/conversations/{conversation_id}/name",
                headers=headers,
                json=payload,
            )
            response.raise_for_status()
            return response.json()
        except httpx.HTTPStatusError as e:
            raise HTTPException(
                status_code=e.response.status_code,
                detail=f"Dify API error: {e.response.text}",
            )
        except httpx.RequestError as e:
            raise HTTPException(
                status_code=500,
                detail=f"Request error: {str(e)}",
            )


@app.post("/api/audio-to-text")
async def audio_to_text(user: str = "default-user"):
    """
    Convert audio to text via Dify's speech-to-text API.
    Note: In production, accept multipart/form-data with audio file.
    """
    raise HTTPException(
        status_code=501,
        detail="Audio-to-text endpoint - implement with multipart/form-data handling. "
               "Forward audio to Dify /audio-to-text endpoint.",
    )


@app.post("/api/text-to-audio")
async def text_to_audio(
    text: str = "",
    message_id: Optional[str] = None,
    user: str = "default-user",
):
    """
    Convert text to audio via Dify's text-to-audio API.
    Provide either text or message_id (to convert a previous message).
    """
    headers = {
        "Authorization": f"Bearer {DIFY_API_KEY}",
        "Content-Type": "application/json",
    }

    payload = {"user": user}
    if message_id:
        payload["message_id"] = message_id
    else:
        payload["text"] = text

    async with httpx.AsyncClient(timeout=60.0) as client:
        try:
            response = await client.post(
                f"{DIFY_BASE_URL}/text-to-audio",
                headers=headers,
                json=payload,
            )
            response.raise_for_status()
            # Return audio content
            return StreamingResponse(
                content=response.iter_bytes(),
                media_type=response.headers.get("content-type", "audio/wav"),
            )
        except httpx.HTTPStatusError as e:
            raise HTTPException(
                status_code=e.response.status_code,
                detail=f"Dify API error: {e.response.text}",
            )
        except httpx.RequestError as e:
            raise HTTPException(
                status_code=500,
                detail=f"Request error: {str(e)}",
            )


@app.get("/api/apps")
async def list_apps():
    """List all generated apps."""
    return {"apps": list(apps_store.values())}


@app.get("/api/apps/{app_id}")
async def get_app(app_id: str):
    """Get app info by ID."""
    if app_id not in apps_store:
        raise HTTPException(status_code=404, detail="App not found")
    return apps_store[app_id]


@app.get("/api/apps/{app_id}/preview")
async def preview_app(app_id: str):
    """Serve the generated HTML file for iframe preview."""
    filepath = GENERATED_DIR / f"{app_id}.html"
    if not filepath.exists():
        raise HTTPException(status_code=404, detail="App HTML file not found")

    html_content = filepath.read_text(encoding="utf-8")
    return HTMLResponse(content=html_content)


@app.delete("/api/apps/{app_id}")
async def delete_app(app_id: str):
    """Delete an app and update persisted data."""
    if app_id not in apps_store:
        raise HTTPException(status_code=404, detail="App not found")

    filepath = GENERATED_DIR / f"{app_id}.html"
    if filepath.exists():
        filepath.unlink()

    del apps_store[app_id]
    save_apps_store()  # Persist deletion to local file
    return {"message": "App deleted successfully"}


@app.get("/api/meta")
async def get_app_meta(user: str = "default-user"):
    """
    Get application meta information from Dify,
    including tool icons used in agent mode.
    """
    headers = {
        "Authorization": f"Bearer {DIFY_API_KEY}",
    }

    params = {"user": user}

    async with httpx.AsyncClient(timeout=30.0) as client:
        try:
            response = await client.get(
                f"{DIFY_BASE_URL}/meta",
                headers=headers,
                params=params,
            )
            response.raise_for_status()
            return response.json()
        except httpx.HTTPStatusError as e:
            raise HTTPException(
                status_code=e.response.status_code,
                detail=f"Dify API error: {e.response.text}",
            )
        except httpx.RequestError as e:
            raise HTTPException(
                status_code=500,
                detail=f"Request error: {str(e)}",
            )


if __name__ == "__main__":
    import uvicorn

    uvicorn.run(app, host="0.0.0.0", port=8000, reload=True)