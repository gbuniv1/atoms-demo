const API_BASE = import.meta.env.VITE_API_BASE || "http://localhost:8000";

export interface ChatResponse {
  answer: string;
  conversation_id: string;
  app_info: AppInfo | null;
}

export interface AppInfo {
  id: string;
  name: string;
  description: string;
  created_at: string;
  html_path: string;
}

export interface ChatMessage {
  id: string;
  role: "user" | "assistant";
  content: string;
  app_info?: AppInfo | null;
  timestamp: Date;
}

export async function sendMessage(
  message: string,
  conversationId?: string
): Promise<ChatResponse> {
  const res = await fetch(`${API_BASE}/api/chat`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({
      message,
      conversation_id: conversationId || undefined,
      user: "web-user",
    }),
  });

  if (!res.ok) {
    throw new Error(`API error: ${res.status}`);
  }

  return res.json();
}

export async function sendMessageStream(
  message: string,
  conversationId: string | undefined,
  onChunk: (chunk: string) => void,
  onEnd: (conversationId: string, appInfo: AppInfo | null) => void,
  onError: (error: string) => void
): Promise<void> {
  const res = await fetch(`${API_BASE}/api/chat/stream`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({
      message,
      conversation_id: conversationId || undefined,
      user: "web-user",
    }),
  });

  if (!res.ok) {
    onError(`API error: ${res.status}`);
    return;
  }

  const reader = res.body?.getReader();
  if (!reader) {
    onError("No response body");
    return;
  }

  const decoder = new TextDecoder();
  let buffer = "";

  while (true) {
    const { done, value } = await reader.read();
    if (done) break;

    buffer += decoder.decode(value, { stream: true });
    const lines = buffer.split("\n");
    buffer = lines.pop() || "";

    for (const line of lines) {
      if (line.startsWith("data: ")) {
        try {
          const data = JSON.parse(line.slice(6));
          if (data.event === "message") {
            onChunk(data.answer);
          } else if (data.event === "message_end") {
            onEnd(data.conversation_id, data.app_info);
          } else if (data.event === "error") {
            onError(data.message);
          }
        } catch {
          // skip invalid JSON
        }
      }
    }
  }
}

export async function fetchApps(): Promise<AppInfo[]> {
  const res = await fetch(`${API_BASE}/api/apps`);
  if (!res.ok) throw new Error(`API error: ${res.status}`);
  const data = await res.json();
  return Array.isArray(data.apps) ? data.apps : [];
}

export async function deleteApp(appId: string): Promise<void> {
  const res = await fetch(`${API_BASE}/api/apps/${appId}`, {
    method: "DELETE",
  });
  if (!res.ok) throw new Error(`API error: ${res.status}`);
}

export function getPreviewUrl(appId: string): string {
  return `${API_BASE}/api/apps/${appId}/preview`;
}