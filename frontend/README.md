# Automation Agent Frontend

The React and Vite frontend for the Personal Automation Agent. It communicates with the FastAPI backend through `src/services/api.js`.

## Run

Start the backend from the repository root:

```powershell
.\venv\Scripts\python.exe -m uvicorn automation_agent.server:app --reload
```

Then, from `frontend/`, install dependencies and start Vite:

```bash
npm install
npm run dev
```

The frontend runs at `http://localhost:5173` and the backend API at `http://127.0.0.1:8000`.

Create a production build with:

```bash
npm run build
```

## Main Source Areas

- `src/pages`: Chat, Task History, Notes, and Scripts views
- `src/components`: shared navigation, chat, task, status, and dialog components
- `src/services/api.js`: FastAPI requests and streamed chat responses
- `src/data/mockData.js`: legacy sample data; current views use the API instead