
import asyncio
import json
from queue import Queue, Empty
from threading import Thread

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import StreamingResponse
from pydantic import BaseModel

from database import (
    initialize_database,
    fetch_tasks,
    fetch_notes,
    fetch_scripts,
    fetch_scheduled_tasks,
    save_note
)
from agent import run_agent
from scheduler import scheduler_loop


app = FastAPI(title="Personal Automation Agent")


app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:5173",
        "http://127.0.0.1:5173"
    ],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.on_event("startup")
async def startup():
    initialize_database()

    app.state.scheduler_task = asyncio.create_task(
        scheduler_loop()
    )


@app.on_event("shutdown")
async def shutdown():
    scheduler_task = getattr(
        app.state,
        "scheduler_task",
        None
    )

    if scheduler_task:
        scheduler_task.cancel()

        try:
            await scheduler_task
        except asyncio.CancelledError:
            pass


class TaskRequest(BaseModel):
    instruction: str


class NoteRequest(BaseModel):
    title: str
    content: str


def format_task(task):
    status_map = {
        "Running": "running",
        "Completed": "completed",
        "Partially Completed": "partial",
        "Failed": "failed"
    }

    return {
        "id": task[0],
        "description": task[1],
        "status": status_map.get(task[2], task[2].lower()),
        "response": task[3],
        "createdAt": task[4] if len(task) > 4 else None,
        "completedAt": task[5] if len(task) > 5 else None
    }


def format_scheduled_task(task):
    status_map = {
        "Scheduled": "scheduled",
        "Running": "running",
        "Completed": "completed",
        "Failed": "failed",
        "Cancelled": "cancelled"
    }

    return {
        "id": task[0],
        "instruction": task[1],
        "scheduledAt": task[2],
        "status": status_map.get(task[3], task[3].lower()),
        "result": task[4],
        "createdAt": task[5],
        "completedAt": task[6]
    }


def format_note(note):
    return {
        "id": note[0],
        "title": note[1],
        "content": note[2],
        "createdAt": note[3] if len(note) > 3 else None
    }


def format_script(script):
    return {
        "id": script[0],
        "title": script[1],
        "version": script[2],
        "content": script[3],
        "createdAt": script[4] if len(script) > 4 else None
    }


@app.get("/")
def home():
    return {
        "message": "Automation Agent API is running"
    }


@app.post("/api/tasks")
def create_task(request: TaskRequest):
    instruction = request.instruction.strip()

    if not instruction:
        raise HTTPException(
            status_code=400,
            detail="Task instruction cannot be empty."
        )

    run_agent(instruction)

    tasks = fetch_tasks()

    if not tasks:
        raise HTTPException(
            status_code=500,
            detail="Task could not be retrieved."
        )

    return format_task(tasks[0])


@app.post("/api/tasks/stream")
async def create_task_stream(request: TaskRequest):
    instruction = request.instruction.strip()

    if not instruction:
        raise HTTPException(
            status_code=400,
            detail="Task instruction cannot be empty."
        )

    event_queue = Queue()
    finished = object()

    def progress_callback(event):
        event_queue.put(event)

    def execute_agent():
        try:
            result = run_agent(
                instruction,
                on_progress=progress_callback
            )

            event_queue.put({
                "type": "result",
                "result": result
            })

        except Exception as error:
            event_queue.put({
                "type": "failed",
                "title": "Backend error",
                "detail": str(error)
            })

        finally:
            event_queue.put(finished)

    async def event_generator():
        worker = Thread(
            target=execute_agent,
            daemon=True
        )

        worker.start()

        try:
            while True:
                try:
                    event = await asyncio.to_thread(
                        event_queue.get,
                        True,
                        1
                    )

                except Empty:
                    yield ": keep-alive\n\n"
                    continue

                if event is finished:
                    break

                yield (
                    "data: "
                    + json.dumps(event, ensure_ascii=False)
                    + "\n\n"
                )

        finally:
            pass

    return StreamingResponse(
        event_generator(),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "Connection": "keep-alive",
            "X-Accel-Buffering": "no"
        }
    )


@app.get("/api/tasks")
def get_tasks():
    tasks = fetch_tasks()
    return [format_task(task) for task in tasks]


@app.get("/api/scheduled-tasks")
def get_scheduled_tasks():
    tasks = fetch_scheduled_tasks()
    return [format_scheduled_task(task) for task in tasks]


@app.get("/api/notes")
def get_notes():
    notes = fetch_notes()
    return [format_note(note) for note in notes]


@app.post("/api/notes")
def create_note(request: NoteRequest):
    title = request.title.strip()
    content = request.content.strip()

    if not title or not content:
        raise HTTPException(
            status_code=400,
            detail="Title and content are required."
        )

    save_note(title, content)

    notes = fetch_notes()

    if not notes:
        raise HTTPException(
            status_code=500,
            detail="Note was saved but could not be retrieved."
        )

    return format_note(notes[0])


@app.get("/api/scripts")
def get_scripts():
    scripts = fetch_scripts()
    return [format_script(script) for script in scripts]
