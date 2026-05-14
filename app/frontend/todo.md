# H5 Chat Assistant & App Manager

## Design
- **Layout**: Left-right split layout - left side for chat, right side for app manager/preview
- **Color Scheme**: Dark theme with accent colors
  - Primary: #6366f1 (Indigo)
  - Background: #0f172a (Slate 900)
  - Surface: #1e293b (Slate 800)
  - Text: #f8fafc (Slate 50)
  - Accent: #22d3ee (Cyan 400)
- **Typography**: Inter / system fonts
- **Key Styles**: Glassmorphism chat bubbles, smooth transitions, modern card design

## Architecture
- Frontend: React + shadcn/ui + Tailwind CSS
- Backend: Python FastAPI (code files provided, user runs locally)
- AI: Dify Chat API called via FastAPI
- App rendering: iframe embed + new window open

## Development Tasks
- [x] Create todo.md and plan
- [x] Write FastAPI backend code (backend/main.py, backend/requirements.txt)
- [x] Create main layout with left-right split (src/pages/Index.tsx)
- [x] Create ChatPanel component (src/components/ChatPanel.tsx)
- [x] Create AppManager component (src/components/AppManager.tsx)
- [x] Create PreviewPanel component with iframe (src/components/PreviewPanel.tsx)
- [x] Create API service layer (src/services/api.ts)
- [x] Run lint and build checks

## Files to Create/Modify
1. `backend/main.py` - FastAPI server with Dify API integration
2. `backend/requirements.txt` - Python dependencies
3. `src/pages/Index.tsx` - Main page with split layout
4. `src/components/ChatPanel.tsx` - Chat interface
5. `src/components/AppManager.tsx` - App list manager
6. `src/components/PreviewPanel.tsx` - iframe preview panel
7. `src/services/api.ts` - API client service
8. `src/App.tsx` - Update routes