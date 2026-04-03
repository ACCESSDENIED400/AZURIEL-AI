# AZURIEL AI

**Guardian Angel of Intelligence**

Azure (blue ocean / Pisces) + riel (from Jerzel) = "God is my help"

---

## About

AZURIEL AI is a complete agentic AI platform that combines angelic wisdom with oceanic depth. It features an intelligent orchestrator that routes your requests to specialized agents -- a coder, builder, researcher, debugger, and system agent -- each designed to handle specific tasks with precision.

The platform includes persistent memory, project scaffolding, web search integration, code execution, and a premium majestic interface with a royal blue and gold theme.

## Features

- **Orchestrator** - Intelligent routing to the best agent for each task
- **Coder Agent** - Writes, edits, and refactors code in any language
- **Builder Agent** - Scaffolds complete full-stack projects from scratch
- **Researcher Agent** - Searches the web and synthesizes information
- **Debugger Agent** - Finds and fixes bugs with detailed explanations
- **System Agent** - Shell commands, installations, and DevOps tasks
- **Memory System** - Persistent memory that learns your preferences
- **Project Management** - Auto-creates project files from AI responses
- **Authentication** - User accounts with superadmin role support
- **Real-time Chat** - WebSocket support for instant responses

## Tech Stack

- **Backend**: Python / Flask / Flask-SocketIO
- **AI**: Groq API (Llama 3.3 70B)
- **Database**: Turso (libSQL) / SQLite
- **Frontend**: Vanilla HTML/CSS/JS with marked.js and highlight.js
- **Deployment**: Render / Gunicorn with gevent

## Setup

### 1. Clone and install dependencies

```bash
git clone <your-repo-url>
cd azuriel-ai
pip install -r requirements.txt
```

### 2. Configure environment variables

Copy the example env file and fill in your keys:

```bash
cp .env.example .env
```

Required variables:
- `GROQ_API_KEY` - Get from https://console.groq.com
- `TURSO_DB_URL` - Your Turso database URL (or use local SQLite)
- `TURSO_AUTH_TOKEN` - Your Turso auth token
- `SECRET_KEY` - A random secret for session management

### 3. Run locally

```bash
python app.py
```

Visit http://localhost:5000

### 4. Deploy to Render

Push to GitHub and connect to Render. The `render.yaml` file handles configuration automatically.

## Default Superadmin

- **Username**: mjzamora1998
- **Password**: s@dm1n@1998!
