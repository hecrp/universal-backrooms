# Backrooms Dashboard

A modern web dashboard for controlling and monitoring AI-to-AI conversations in the Backrooms.

## Features

- **Launch Conversations**: Configure and start AI conversations with an intuitive form
- **Real-time Streaming**: Watch messages appear in real-time via WebSocket
- **Multiple Model Support**: Use any configured model (Claude, GPT, Ollama, etc.)
- **Template Selection**: Choose from available conversation templates
- **Conversation Control**: Pause, resume, or stop running conversations
- **Cost & Token Tracking**: Monitor usage in real-time
- **Export**: Download conversation logs as JSON

## Architecture

```
┌─────────────────────────────────────────────────────────────────┐
│                        Frontend (React)                         │
│  ┌───────────┐  ┌────────────────┐  ┌──────────────────────┐   │
│  │  Sidebar  │  │ ConversationForm │  │  ConversationView  │   │
│  │           │  │                  │  │                    │   │
│  │ - Active  │  │ - Models        │  │ - Messages         │   │
│  │ - History │  │ - Templates     │  │ - Typing indicator │   │
│  │ - Stats   │  │ - Settings      │  │ - Status bar       │   │
│  └───────────┘  └────────────────┘  └──────────────────────┘   │
│                           │                    │                │
│                     REST API            WebSocket               │
└─────────────────────────────┬─────────────────┬─────────────────┘
                              │                 │
┌─────────────────────────────┴─────────────────┴─────────────────┐
│                        Backend (FastAPI)                         │
│  ┌─────────────────────┐  ┌──────────────────────────────────┐  │
│  │   REST Endpoints    │  │      WebSocket Handler           │  │
│  │                     │  │                                  │  │
│  │ GET  /api/models    │  │ /ws/conversations/{id}           │  │
│  │ GET  /api/templates │  │                                  │  │
│  │ POST /api/conv...   │  │ - Real-time message streaming    │  │
│  └─────────────────────┘  │ - Control commands (pause/stop)  │  │
│            │              └──────────────────────────────────┘  │
│            └────────────────────────┬───────────────────────────┘
│                                     │
│  ┌──────────────────────────────────┴───────────────────────────┐
│  │                   Backrooms Module                            │
│  │                                                               │
│  │  SessionOrchestrator → Providers → Models → StreamingRenderer │
│  └───────────────────────────────────────────────────────────────┘
└──────────────────────────────────────────────────────────────────┘
```

## Quick Start

### Prerequisites

- Python 3.10+
- Node.js 18+
- API keys configured in `.env` (ANTHROPIC_API_KEY, OPENAI_API_KEY, etc.)

### 1. Install Backend Dependencies

```bash
cd backrooms-dashboard/backend
pip install -r requirements.txt
```

### 2. Install Frontend Dependencies

```bash
cd backrooms-dashboard/frontend
npm install
```

### 3. Start the Backend

```bash
cd backrooms-dashboard/backend
python main.py
```

The API will be available at http://localhost:8000

### 4. Start the Frontend

```bash
cd backrooms-dashboard/frontend
npm run dev
```

The dashboard will be available at http://localhost:5173

## API Reference

### REST Endpoints

| Method | Endpoint | Description |
|--------|----------|-------------|
| GET | /api/models | List available models |
| GET | /api/templates | List templates by category |
| POST | /api/conversations | Create new conversation |
| GET | /api/conversations | List all conversations |
| GET | /api/conversations/:id | Get conversation status |
| DELETE | /api/conversations/:id | Stop conversation |
| POST | /api/conversations/:id/pause | Pause conversation |
| POST | /api/conversations/:id/resume | Resume conversation |

### WebSocket

Connect to `/ws/conversations/{id}` to receive real-time updates:

```typescript
// Message types
type MessageType = 
  | 'state'      // Initial state
  | 'history'    // Existing messages
  | 'message'    // New message
  | 'typing'     // Typing indicator
  | 'status'     // Status change
  | 'error'      // Error occurred
  | 'session_end' // Conversation completed
```

Send control commands:

```json
{ "action": "pause" }
{ "action": "resume" }
{ "action": "stop" }
```

## Development

### Project Structure

```
backrooms-dashboard/
├── backend/
│   ├── main.py                 # FastAPI entry point
│   ├── routes/
│   │   ├── conversations.py    # REST endpoints
│   │   └── websocket.py        # WebSocket handlers
│   ├── services/
│   │   ├── runner_service.py   # Conversation management
│   │   └── streaming_session.py # Async session runner
│   └── requirements.txt
├── frontend/
│   ├── src/
│   │   ├── components/         # React components
│   │   ├── hooks/              # Custom hooks
│   │   ├── stores/             # Zustand state
│   │   ├── types/              # TypeScript types
│   │   └── api/                # API client
│   ├── package.json
│   └── vite.config.ts
└── README.md
```

## Tech Stack

- **Backend**: FastAPI, Python 3.10+
- **Frontend**: React 18, TypeScript, Vite
- **UI**: TailwindCSS, Lucide Icons
- **State**: Zustand
- **Real-time**: WebSocket
- **Markdown**: react-markdown

## License

MIT
