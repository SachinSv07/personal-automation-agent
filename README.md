# Personal Automation Agent

A personal AI-powered automation agent that turns natural-language instructions into executable tasks.

Built with Python, Groq, FastAPI, and React, the agent can interact with files, manage notes, generate scripts, conduct web research, and schedule tasks for background execution.

## Features

- **Natural Language Task Execution** – Describe what you want, and the agent decides which tools to use.
- **Tool Calling** – Uses an LLM to select and execute Python tools based on user instructions.
- **Web Research** – Searches the web, extracts relevant content, and generates research reports.
- **Notes Management** – Create and retrieve notes through natural-language instructions.
- **Script Generation** – Generate and manage multiple script versions.
- **File Management** – Create, read, search, and write files.
- **Task Scheduling** – Schedule instructions for future execution, with a background scheduler.
- **Task History** – Track executions, results, and scheduled tasks through a React dashboard.

## Tech Stack

| Component | Technology |
|---|---|
| AI Model | Groq API (`openai/gpt-oss-20b`) |
| Backend | Python, FastAPI |
| Frontend | React, Vite |
| Styling | Tailwind CSS |
| Database | SQLite |
| Web Research | DDGS, Requests, BeautifulSoup |
| API Communication | REST API, Server-Sent Events |

## Architecture

```text
                User
                  |
                  v
          React Dashboard
                  |
                  v
             FastAPI
                  |
                  v
             Groq LLM
                  |
          Tool Selection
                  |
                  v
          Python Tool System
          /      |       \
       Files    Notes    Research
                  |
             SQLite DB
                  |
          Background Scheduler
```

## Project Structure

```text
personal-automation-agent/
│
├── frontend/
│   ├── src/
│   │   ├── components/
│   │   ├── pages/
│   │   └── services/
│   └── package.json
│
├── agent.py
├── tools.py
├── database.py
├── server.py
├── scheduler.py
├── web_search.py
├── web_reader.py
├── research.py
├── research_analyzer.py
├── main.py
│
├── .env.example
├── .gitignore
└── README.md
```

## Getting Started

### Prerequisites

- Python 3.10+
- Node.js and npm
- A Groq API key

### 1. Clone the repository

```bash
git clone https://github.com/YOUR_USERNAME/personal-automation-agent.git
cd personal-automation-agent
```

### 2. Set up the backend

Create and activate a virtual environment:

**Windows PowerShell:**

```powershell
python -m venv venv
.\venv\Scripts\Activate.ps1
```

Install Python dependencies:

```powershell
pip install groq python-dotenv fastapi uvicorn requests beautifulsoup4 ddgs
```

### 3. Configure environment variables

Create a `.env` file in the project root:

```env
GROQ_API_KEY=your_groq_api_key
```

Get an API key from [Groq Console](https://console.groq.com/keys).

### 4. Start the backend

```powershell
uvicorn server:app --reload
```

The backend runs at:

`http://127.0.0.1:8000`

### 5. Set up the frontend

Open another terminal:

```powershell
cd frontend
npm install
npm run dev
```

The frontend runs at:

`http://localhost:5173`

## How It Works

1. The user submits an instruction through the dashboard.
2. The backend sends the instruction and available tool definitions to the Groq model.
3. The model selects the appropriate tools and provides their arguments.
4. Python validates and executes the requested tools.
5. Tool results are returned to the model for further processing when needed.
6. The final response is displayed in the dashboard.
7. Task information and execution results are stored in SQLite.

Scheduled tasks are monitored by a background scheduler while the backend is running.

## Current Status

The project currently supports task execution, web research, file operations, notes, script generation, and background task scheduling.

Future improvements may include MCP integration, additional external service integrations, and more advanced task monitoring.

## Security Notes

- Keep your Groq API key in `.env`.
- Never commit `.env`, `agent.db`, virtual environments, or `node_modules`.
- Review file-operation instructions carefully before allowing the agent to modify important files.

## License

This project is currently available for personal and educational use. A formal license can be added separately.
