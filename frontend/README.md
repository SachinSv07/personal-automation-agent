# Automation Agent: Frontend

Frontend-only foundation for the Personal Automation Agent. It uses mock data and does not run any tasks.

## Run

```bash
npm install
npm run dev
```

Build with `npm run build`.

## Structure

- `src/pages`: Overview, Task History, Notes, Scripts
- `src/components`: Sidebar, TaskInput, TaskList, TaskItem, StatusIndicator, EmptyState, plus Modal and TaskDetails
- `src/services/api.js`: the only place that touches data. Each function lists the FastAPI endpoint it will call.
- `src/data/mockData.js`: mock data, to be removed once the API is connected

## Connecting the FastAPI backend

1. Replace the function bodies in `src/services/api.js` with `fetch` calls (return shapes should stay the same).
2. Add a dev proxy in `vite.config.js`: `server: { proxy: { '/api': 'http://localhost:8000' } }`.
3. Task status values used by the UI: `running`, `completed`, `partial`, `failed`.
