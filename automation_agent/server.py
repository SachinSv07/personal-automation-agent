
import asyncio
import json
import os

from queue import Queue, Empty
from threading import Thread, Event, Lock

from fastapi import FastAPI, HTTPException, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import StreamingResponse
from pydantic import BaseModel

from .database import (
    initialize_database,
    fetch_tasks,
    fetch_notes,
    fetch_scripts,
    fetch_scheduled_tasks,
    save_note,
    create_conversation,
    fetch_conversations,
    fetch_conversation,
    fetch_conversation_messages,
    fetch_conversation_activity,
    conversation_title_from_message,
    update_conversation
)

from .agent import run_agent
from .scheduler import scheduler_loop
from .mcp_approvals import (
    get_pending_mcp_approvals,
    resolve_mcp_approval,
    validate_mcp_approval_content
)
from .graph_agent import get_graph_pending_approval, resume_graph_agent
from .file_attachments import (
    MAX_ATTACHMENT_COUNT,
    MAX_FILE_BYTES,
    extract_attachments,
)


app = FastAPI(title="Personal Automation Agent")

frontend_origins = {
    "http://localhost:5173",
    "http://127.0.0.1:5173",
}
frontend_origins.update(
    origin.strip().rstrip("/")
    for origin in os.getenv("FRONTEND_ORIGINS", "").split(",")
    if origin.strip()
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=sorted(frontend_origins),
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# --------------------------------------------------
# ACTIVE AGENT RUNS
# --------------------------------------------------

active_runs = {}

active_runs_lock = Lock()


# --------------------------------------------------
# STARTUP / SHUTDOWN
# --------------------------------------------------

@app.on_event("startup")
async def startup():

    initialize_database()

    app.state.scheduler_task = asyncio.create_task(
        scheduler_loop()
    )


@app.on_event("shutdown")
async def shutdown():

    # Signal all active conversation runs to stop.
    with active_runs_lock:

        for cancel_event in active_runs.values():
            cancel_event.set()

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


# --------------------------------------------------
# REQUEST MODELS
# --------------------------------------------------

class TaskRequest(BaseModel):
    instruction: str


class NoteRequest(BaseModel):
    title: str
    content: str


class ConversationRequest(BaseModel):
    title: str = "New conversation"


class MessageRequest(BaseModel):
    message: str


class McpApprovalRequest(BaseModel):
    approval_id: str
    action: str
    content: dict | None = None


# --------------------------------------------------
# RESPONSE FORMATTERS
# --------------------------------------------------

def format_task(task):

    status_map = {
        "Running": "running",
        "Completed": "completed",
        "Partially Completed": "partial",
        "Failed": "failed",
        "Waiting for Input": "waiting_for_user",
        "Cancelled": "cancelled"
    }

    return {
        "id": task[0],
        "description": task[1],
        "status": status_map.get(
            task[2],
            task[2].lower()
        ),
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
        "status": status_map.get(
            task[3],
            task[3].lower()
        ),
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


def format_conversation(conversation):

    return {
        "id": conversation[0],
        "title": conversation[1],
        "status": conversation[2],
        "createdAt": conversation[3],
        "updatedAt": conversation[4]
    }


def format_activity(activity):

    return {
        "id": activity["id"],
        "taskId": activity["task_id"],
        "tool": activity["tool"],
        "arguments": activity["arguments"],
        "result": activity["result"],
        "status": activity["status"],
        "createdAt": activity["created_at"]
    }


# --------------------------------------------------
# STREAMING HELPER
# --------------------------------------------------

def create_agent_stream(
    instruction,
    conversation_id=None,
    attachment_context=None,
):

    event_queue = Queue()
    finished = object()

    cancel_event = Event()

    # Register this run before starting its worker.
    if conversation_id is not None:

        with active_runs_lock:

            if conversation_id in active_runs:

                raise HTTPException(
                    status_code=409,
                    detail="An agent is already running in this conversation."
                )

            active_runs[conversation_id] = cancel_event

    def progress_callback(event):

        event_queue.put(event)

    def execute_agent():

        try:

            result = run_agent(
                instruction,
                on_progress=progress_callback,
                conversation_id=conversation_id,
                cancel_event=cancel_event,
                attachment_context=attachment_context,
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

            # Remove only this run's cancellation event.
            if conversation_id is not None:

                with active_runs_lock:

                    if active_runs.get(conversation_id) is cancel_event:
                        active_runs.pop(conversation_id, None)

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
                    + json.dumps(
                        event,
                        ensure_ascii=False,
                        default=str
                    )
                    + "\n\n"
                )

        finally:
            # The agent worker is allowed to finish independently.
            # A disconnected browser does not silently cancel its task.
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


# --------------------------------------------------
# HOME
# --------------------------------------------------

@app.get("/")
def home():

    return {
        "message": "Automation Agent API is running"
    }


# --------------------------------------------------
# EXISTING TASK ENDPOINTS
# --------------------------------------------------

@app.post("/api/tasks")
def create_task_endpoint(request: TaskRequest):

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

    return create_agent_stream(instruction)


@app.get("/api/tasks")
def get_tasks():

    tasks = fetch_tasks()

    return [
        format_task(task)
        for task in tasks
    ]


# --------------------------------------------------
# CONVERSATION ENDPOINTS
# --------------------------------------------------

@app.post("/api/conversations")
def new_conversation(request: ConversationRequest):

    title = request.title.strip()

    if not title:
        title = "New conversation"

    conversation_id = create_conversation(title)

    conversation = fetch_conversation(
        conversation_id
    )

    return format_conversation(conversation)


@app.get("/api/conversations")
def get_conversations():

    conversations = fetch_conversations()

    return [
        format_conversation(conversation)
        for conversation in conversations
    ]


@app.get("/api/conversations/{conversation_id}")
def get_conversation_details(conversation_id: int):

    conversation = fetch_conversation(
        conversation_id
    )

    if not conversation:

        raise HTTPException(
            status_code=404,
            detail="Conversation not found."
        )

    messages = fetch_conversation_messages(
        conversation_id
    )

    activities = fetch_conversation_activity(
        conversation_id
    )

    with active_runs_lock:
        is_running = conversation_id in active_runs

    pending_approvals = get_pending_mcp_approvals(conversation_id)
    if not pending_approvals and not is_running:
        persisted_approval = get_graph_pending_approval(conversation_id)
        if persisted_approval:
            pending_approvals = [persisted_approval]
    is_running = is_running or bool(pending_approvals)

    return {
        "conversation": format_conversation(conversation),
        "messages": messages,
        "activities": [
            format_activity(activity)
            for activity in activities
        ],
        "isRunning": is_running,
        "pendingApprovals": pending_approvals
    }


@app.post("/api/conversations/{conversation_id}/messages/stream")
async def send_conversation_message(
    conversation_id: int,
    request: Request
):
    attachments = []
    if request.headers.get("content-type", "").startswith("multipart/form-data"):
        form = await request.form()
        message = form.get("message", "")
        uploaded_files = form.getlist("files")
        if len(uploaded_files) > MAX_ATTACHMENT_COUNT:
            raise HTTPException(
                status_code=400,
                detail=f"Attach no more than {MAX_ATTACHMENT_COUNT} files at once.",
            )
        for uploaded_file in uploaded_files:
            if not hasattr(uploaded_file, "filename") or not hasattr(uploaded_file, "read"):
                raise HTTPException(status_code=400, detail="Invalid attachment upload.")
            try:
                content = await uploaded_file.read(MAX_FILE_BYTES + 1)
            finally:
                await uploaded_file.close()
            attachments.append((uploaded_file.filename, content))
    else:
        try:
            request_data = MessageRequest.model_validate(await request.json())
        except (TypeError, ValueError):
            raise HTTPException(status_code=400, detail="Invalid message request.")
        message = request_data.message

    if not isinstance(message, str):
        raise HTTPException(status_code=400, detail="Message must be text.")

    message = message.strip()

    if not message and not attachments:

        raise HTTPException(
            status_code=400,
            detail="Message or at least one attachment is required."
        )

    try:
        extracted = extract_attachments(attachments)
    except ValueError as error:
        raise HTTPException(status_code=400, detail=str(error)) from error

    attachment_names = [item["name"] for item in extracted["files"]]
    stored_message = message
    if attachment_names:
        stored_message = "\n\n".join(part for part in (
            message,
            "Attached files: " + ", ".join(attachment_names),
        ) if part)

    conversation = fetch_conversation(
        conversation_id
    )

    if not conversation:

        raise HTTPException(
            status_code=404,
            detail="Conversation not found."
        )

    # Reject another message if this conversation is busy.
    with active_runs_lock:

        if conversation_id in active_runs:

            raise HTTPException(
                status_code=409,
                detail="An agent is already running in this conversation."
            )

    conversation_title = None
    if conversation[1] == "New conversation":
        conversation_title = conversation_title_from_message(stored_message)

    update_conversation(
        conversation_id,
        "active",
        title=conversation_title
    )

    return create_agent_stream(
        stored_message,
        conversation_id=conversation_id,
        attachment_context=extracted["context"] or None,
    )


@app.post("/api/conversations/{conversation_id}/approvals")
def respond_to_mcp_approval(
    conversation_id: int,
    request: McpApprovalRequest
):
    conversation = fetch_conversation(conversation_id)
    if not conversation:
        raise HTTPException(
            status_code=404,
            detail="Conversation not found."
        )

    if request.action not in {"accept", "decline", "cancel"}:
        raise HTTPException(
            status_code=400,
            detail="Approval action must be accept, decline, or cancel."
        )

    content = request.content or {}
    persisted_approval = get_graph_pending_approval(conversation_id)
    if request.action == "accept" and persisted_approval:
        if persisted_approval.get("id") == request.approval_id and not validate_mcp_approval_content(
            persisted_approval,
            content
        ):
            raise HTTPException(
                status_code=422,
                detail="Approval fields do not match the requested schema."
            )

    resolved = resolve_mcp_approval(
        conversation_id,
        request.approval_id,
        request.action,
        content
    )
    if resolved:
        return {"success": True, "resuming": True}

    if not persisted_approval or persisted_approval.get("id") != request.approval_id:
        raise HTTPException(
            status_code=404,
            detail="This MCP approval is no longer active."
        )

    cancel_event = Event()
    with active_runs_lock:
        if conversation_id in active_runs:
            raise HTTPException(
                status_code=409,
                detail="This conversation is already resuming."
            )
        active_runs[conversation_id] = cancel_event

    def resume_saved_run():
        try:
            resume_graph_agent(
                conversation_id,
                request.approval_id,
                {"action": request.action, "content": content},
                cancel_event=cancel_event,
            )
        except Exception as error:
            print(f"Could not resume conversation {conversation_id}: {error}")
        finally:
            with active_runs_lock:
                if active_runs.get(conversation_id) is cancel_event:
                    active_runs.pop(conversation_id, None)

    Thread(target=resume_saved_run, daemon=True).start()

    return {"success": True, "resuming": True}


@app.post("/api/conversations/{conversation_id}/stop")
def stop_conversation(conversation_id: int):

    conversation = fetch_conversation(
        conversation_id
    )

    if not conversation:

        raise HTTPException(
            status_code=404,
            detail="Conversation not found."
        )

    with active_runs_lock:

        cancel_event = active_runs.get(
            conversation_id
        )

        if cancel_event is None:

            return {
                "success": False,
                "message": "No active agent run was found."
            }

        cancel_event.set()

    return {
        "success": True,
        "message": "Stop requested. The agent will stop at its next safe checkpoint."
    }


# --------------------------------------------------
# SCHEDULED TASKS
# --------------------------------------------------

@app.get("/api/scheduled-tasks")
def get_scheduled_tasks():

    tasks = fetch_scheduled_tasks()

    return [
        format_scheduled_task(task)
        for task in tasks
    ]


# --------------------------------------------------
# NOTES
# --------------------------------------------------

@app.get("/api/notes")
def get_notes():

    notes = fetch_notes()

    return [
        format_note(note)
        for note in notes
    ]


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

    return format_note(notes[-1])


# --------------------------------------------------
# SCRIPTS
# --------------------------------------------------

@app.get("/api/scripts")
def get_scripts():

    scripts = fetch_scripts()

    return [
        format_script(script)
        for script in scripts
    ]
