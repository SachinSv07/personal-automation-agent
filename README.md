# Personal Automation Agent

A personal AI-powered automation agent that turns natural-language instructions into executable tasks.

Built with Python, Groq, FastAPI, and React, the agent can interact with files, manage notes, generate scripts, conduct web research, use Google Calendar and Drive, automate browser actions, and schedule tasks for background execution.

## Features

- **Natural Language Task Execution** – Describe what you want, and the agent decides which tools to use.
- **Tool Calling** – Uses an LLM to select and execute Python tools based on user instructions.
- **Web Research** – Searches the web, extracts relevant content, and generates research reports.
- **Notes Management** – Create and retrieve notes through natural-language instructions.
- **Script Generation** – Generate and manage multiple script versions.
- **File Management** – Create, read, search, and write files.
- **Chat File Attachments** – Attach up to five UTF-8 text, Markdown, CSV, JSON, PDF, or DOCX files (5 MB each) for read-only analysis. The latest upload's extracted text is kept in local SQLite storage for follow-up questions and replaced by the next upload in that conversation.
- **Task Scheduling** – Schedule instructions for future execution, with a background scheduler.
- **Task History** – Track executions, results, and scheduled tasks through a React dashboard.
- **Google Calendar MCP** – Manage calendars and events, find availability, and respond to invitations.
- **Google Drive MCP** – Search, read, create, copy, move, and manage Drive files, with approval for sensitive actions.
- **Google Docs MCP** – Read document structure and apply requested document updates.
- **Google Sheets MCP** – Read spreadsheet values and metadata, and apply requested cell or sheet updates.
- **Browser Automation** – Navigate webpages, inspect content, interact with forms, and capture screenshots through Playwright MCP.

## Tech Stack

| Component | Technology |
|---|---|
| AI Model | Groq API (`openai/gpt-oss-20b`) |
| Backend | Python, FastAPI |
| Frontend | React, Vite |
| Styling | Tailwind CSS |
| Database | SQLite |
| Integrations | Google Calendar, Drive, Docs, and Sheets MCP; Playwright MCP |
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
             FastAPI API
                  |
            LangGraph flow
             /          \
          Groq       Tool node
                        |
              Python and MCP tools
                 /          \
        SQLite task DB   MCP approval
                         interrupt
                             |
                         Chat UI

       Background scheduler invokes the same graph
```

## Project Structure

```text
personal-automation-agent/
│
├── automation_agent/
│   ├── __init__.py
│   ├── agent.py
│   ├── calendar_auth.py
│   ├── calendar_tools.py
│   ├── database.py
│   ├── drive_auth.py
│   ├── drive_tools.py
│   ├── graph_agent.py
│   ├── main.py
│   ├── paths.py
│   ├── playwright_tools.py
│   ├── research.py
│   ├── research_analyzer.py
│   ├── scheduler.py
│   ├── server.py
│   ├── tools.py
│   ├── web_reader.py
│   └── web_search.py
│
├── frontend/
│   ├── src/
│   │   ├── components/
│   │   ├── pages/
│   │   └── services/
│   └── package.json
│
├── .env                  # local configuration; do not commit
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
pip install groq python-dotenv fastapi uvicorn python-multipart pypdf python-docx requests beautifulsoup4 ddgs httpx2 mcp google-auth google-auth-oauthlib langgraph==1.2.25 langgraph-checkpoint-sqlite==3.1.3
```

### 3. Configure environment variables

Create a `.env` file in the project root:

```env
GROQ_API_KEY=your_groq_api_key
GOOGLE_CLIENT_ID=your_google_oauth_client_id
GOOGLE_CLIENT_SECRET=your_google_oauth_client_secret
```

Get an API key from [Groq Console](https://console.groq.com/keys).
Google OAuth values are needed when setting up Calendar, Drive, Docs, or Sheets access.

### 4. Start the backend

```powershell
python -m uvicorn automation_agent.server:app --reload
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

To run the interactive terminal client instead of the web app:

```powershell
python -m automation_agent.main
```

## How It Works

1. The user submits an instruction through the dashboard.
2. The backend sends the instruction and available tool definitions to the Groq model.
3. The model selects the appropriate tools and provides their arguments.
4. Python validates and executes the requested tools.
5. Tool results are returned to the model for further processing when needed.
6. The final response is displayed in the dashboard.
7. Task information and execution results are stored in SQLite.

LangGraph controls model/tool iteration while the existing Groq client, tool
registry, and task/message persistence remain in place. Graph checkpoints and
approval interrupts are stored in the separate root-level
`agent_graph_checkpoints.sqlite` database; the existing `agent.db` is not used
for graph checkpoints. Keep the `.env`, `agent.db`, Calendar token, and Drive
token in the repository root.

Scheduled tasks are monitored by a background scheduler while the backend is running.

## Google Drive MCP Setup

The agent connects to Google's official Drive MCP service at
`https://drivemcp.googleapis.com/mcp/v1`. The service is currently in
Google Workspace Developer Preview. The app exposes all 15 native Drive MCP
operations, including search, generic file creation (Google Docs, Sheets,
Slides, uploaded files, and folders), metadata, read/download, copy, access
requests, shared-drive listing, revisions, moves, and trashing. It also has
an app-level batch-move convenience tool. Trashing, access requests, and
content/revision writes require an explicit user request. When Google requires
confirmation, chat pauses and presents Google's approval choices.

1. In Google Cloud, enable the Google Drive API and Drive MCP service, and
        configure an OAuth client for an AI-powered agent. See Google's
        [Drive MCP setup guide](https://developers.google.com/workspace/drive/api/guides/configure-mcp-server).
2. Ensure `.env` contains `GOOGLE_CLIENT_ID` and `GOOGLE_CLIENT_SECRET` for
        that OAuth client. The Drive token needs the
        `https://www.googleapis.com/auth/drive` scope so it can move existing files.
3. Run the OAuth flow once:

        ```powershell
        .\venv\Scripts\python.exe -m automation_agent.drive_auth
        ```

        A browser window opens for Google sign-in. The resulting `drive_token.json`
        is stored locally and ignored by Git.
4. Restart the backend. The agent can then use the registered Drive tools
        when explicitly requested.

### Using Google Drive on Render

Render does not receive the local `drive_token.json` from Git, and the local
browser authorization flow cannot run on the hosted service. To provide the
token without committing it:

1. Run the Drive authorization command locally as above.
2. Open the generated `drive_token.json` locally and copy its complete JSON
        contents. Treat this value like a password; do not paste it into chat or
        commit it.
3. In the Render backend service's **Environment** settings, add
        `GOOGLE_DRIVE_TOKEN_JSON` and paste the JSON contents as its value.
4. Save the setting and redeploy the Render backend. The backend uses that
        token when the local token file is absent and refreshes it when required.

The token grants access to the authorized Google account. If it is exposed,
revoke it in the Google Account security settings and authorize again. This
setup provides Drive access; Calendar uses a separate token and needs its own
hosted configuration.

The Drive scope grants broad access to the signed-in account's Drive. The
agent is instructed not to scan Drive broadly. If the agent reads or downloads
a file, its extracted content is sent to the configured Groq model. Google
determines when approval is required based on the action and resource policies.

## Google Docs and Sheets MCP Setup

The agent also connects to Google's official Docs and Sheets MCP services at
`https://docsmcp.googleapis.com/mcp/v1` and
`https://sheetsmcp.googleapis.com/mcp/v1`. These expose document read/update
operations and spreadsheet read, value/formula, append, clear, dimension, copy,
and batch-update operations. Sensitive writes continue to use Google's MCP
approval prompts.

1. In Google Cloud, enable the Google Docs API, Docs MCP API, Google Sheets API,
        and Sheets MCP API. Configure the OAuth client for an AI-powered agent as
        described in Google's [Workspace MCP setup guide](https://developers.google.com/workspace/guides/configure-mcp-servers).
2. The existing `drive_token.json` is reused. Its
        `https://www.googleapis.com/auth/drive` scope is accepted by the Docs and
        Sheets MCP tools; authorize again with `python -m automation_agent.drive_auth`
        if that token is missing or invalid.
3. Restart the backend. Requests mentioning Docs or Sheets can now use their
        service-specific MCP tools, while Drive remains responsible for file search
        and creating new Google Workspace files.

## Current Status

The application currently supports task execution, web research, file operations, notes, script generation, background scheduling, Google Calendar, Drive, Docs, and Sheets MCP integrations, and Playwright browser automation.

## Deploying the Web App

For a Vercel frontend and Render backend, configure these service environment
variables after deployment:

- **Vercel frontend:** `API_BASE_URL` = the Render backend URL followed by
        `/api`, for example `https://your-agent.onrender.com/api`.
- **Render backend:** `FRONTEND_ORIGINS` = the Vercel site origin, for example
        `https://your-agent.vercel.app`. Include any additional custom domain as a
        comma-separated origin. Do not include `/api` or a trailing slash.

Vite embeds the API URL in the frontend bundle at build time, so this value is
visible to visitors and must not contain secrets. Redeploy the frontend after
changing `API_BASE_URL`. Restart or redeploy the backend after
changing `FRONTEND_ORIGINS`. These settings enable browser requests between the
two services but do not authenticate users or protect the API; add backend
authentication before exposing private agent data or actions publicly.

## Security Notes

- Keep your Groq API key in `.env`.
- Never commit `.env`, `agent.db`, `calendar_token.json`, `drive_token.json`, virtual environments, or `node_modules`.
- Review file-operation instructions carefully before allowing the agent to modify important files.

## License

This project is currently available for personal and educational use. A formal license can be added separately.
