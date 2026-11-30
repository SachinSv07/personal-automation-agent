
from pathlib import Path
from datetime import datetime

from calendar_tools import (
    calendar_list_calendars,
    calendar_list_events,
    calendar_search_events,
    calendar_get_event,
    calendar_create_event,
    calendar_update_event,
    calendar_delete_event,
    calendar_suggest_time,
    calendar_respond_to_event,
)

from database import (
    save_note,
    fetch_notes,
    save_script,
    fetch_scripts,
    create_scheduled_task as db_create_scheduled_task,
    fetch_scheduled_tasks as db_fetch_scheduled_tasks,
    update_scheduled_task as db_update_scheduled_task
)

from research import research_web as collect_research
from research_analyzer import analyze_research


# --------------------------------
# PATH CONFIGURATION
# --------------------------------

PROJECT_ROOT = Path(__file__).resolve().parent

WORKSPACE = PROJECT_ROOT / "workspace"
WORKSPACE.mkdir(exist_ok=True)

ALLOWED_EXTENSIONS = {
    ".txt", ".md", ".json", ".csv",
    ".py", ".js", ".jsx", ".ts", ".tsx",
    ".html", ".css", ".yaml", ".yml",
    ".toml", ".log"
}

MAX_FILE_SIZE = 200 * 1024

PROTECTED_PROJECT_NAMES = {
    ".env",
    ".git",
    "venv",
    ".venv",
    "__pycache__",
    "agent.db",
    "agent.py",
    "tools.py",
    "database.py",
    "server.py",
    "main.py"
}


def resolve_workspace_path(path="."):

    target = (WORKSPACE / path).resolve()

    try:
        target.relative_to(WORKSPACE.resolve())
    except ValueError:
        raise ValueError(
            "Access outside the workspace is not allowed."
        )

    return target


def validate_text_file(path):

    if path.suffix.lower() not in ALLOWED_EXTENSIONS:
        raise ValueError("This file type is not supported.")

    return path


def resolve_project_file(path):

    target = (PROJECT_ROOT / path).resolve()

    try:
        target.relative_to(PROJECT_ROOT.resolve())
    except ValueError:
        raise ValueError(
            "Access outside the project folder is not allowed."
        )

    if target.parent != PROJECT_ROOT.resolve():
        raise ValueError(
            "Project files can only be created directly "
            "inside the main project folder."
        )

    if target.name.lower() in PROTECTED_PROJECT_NAMES:
        raise ValueError(
            "This project file or folder is protected."
        )

    if target.name.startswith("."):
        raise ValueError(
            "Hidden project files cannot be created."
        )

    if target.suffix.lower() != ".txt":
        raise ValueError(
            "Only .txt files can currently be created "
            "in the main project folder."
        )

    return target


# --------------------------------
# NOTE TOOLS
# --------------------------------

def create_note(title, content):

    save_note(title, content)

    return f"Note '{title}' saved successfully."


def read_notes():

    notes = fetch_notes()

    if not notes:
        return "No notes found."

    return [
        {
            "id": note[0],
            "title": note[1],
            "content": note[2]
        }
        for note in notes
    ]


# --------------------------------
# SCRIPT TOOLS
# --------------------------------

def create_script(idea, version, content):

    save_script(idea, version, content)

    return f"Saved {version} for: {idea}"


def read_scripts():

    scripts = fetch_scripts()

    if not scripts:
        return "No scripts saved yet."

    return [
        {
            "id": script[0],
            "idea": script[1],
            "version": script[2],
            "content": script[3]
        }
        for script in scripts
    ]


# --------------------------------
# TIME TOOL
# --------------------------------

def get_current_time():

    return datetime.now().strftime("%Y-%m-%d %H:%M:%S")


# --------------------------------
# SCHEDULING TOOLS
# --------------------------------

def schedule_task(instruction, scheduled_at):

    if not isinstance(instruction, str) or not instruction.strip():
        return {
            "success": False,
            "error": "A valid task instruction is required."
        }

    if not isinstance(scheduled_at, str):
        return {
            "success": False,
            "error": "scheduled_at must be an ISO 8601 date/time string."
        }

    try:
        scheduled_time = datetime.fromisoformat(scheduled_at)

        if scheduled_time.tzinfo is not None:
            current_time = datetime.now().astimezone()
        else:
            current_time = datetime.now()

        if scheduled_time <= current_time:
            return {
                "success": False,
                "error": "The scheduled time must be in the future."
            }

        task_id = db_create_scheduled_task(
            instruction.strip(),
            scheduled_time.isoformat()
        )

        return {
            "success": True,
            "task_id": task_id,
            "instruction": instruction.strip(),
            "scheduled_at": scheduled_time.isoformat(),
            "status": "Scheduled",
            "message": "Task scheduled successfully."
        }

    except ValueError:
        return {
            "success": False,
            "error": "Invalid date/time. Use ISO 8601 format, such as 2026-12-01T10:00:00."
        }

    except Exception as error:
        return {
            "success": False,
            "error": str(error)
        }


def list_scheduled_tasks():

    tasks = db_fetch_scheduled_tasks()

    if not tasks:
        return {
            "success": True,
            "tasks": [],
            "message": "No scheduled tasks found."
        }

    return {
        "success": True,
        "tasks": [
            {
                "id": task[0],
                "instruction": task[1],
                "scheduled_at": task[2],
                "status": task[3],
                "result": task[4],
                "created_at": task[5],
                "completed_at": task[6]
            }
            for task in tasks
        ]
    }


def cancel_scheduled_task(task_id):

    try:
        task_id = int(task_id)

        tasks = db_fetch_scheduled_tasks()

        task = next(
            (item for item in tasks if item[0] == task_id),
            None
        )

        if task is None:
            return {
                "success": False,
                "error": f"Scheduled task {task_id} was not found."
            }

        if task[3] != "Scheduled":
            return {
                "success": False,
                "error": (
                    f"Task {task_id} cannot be cancelled "
                    f"because its status is '{task[3]}'."
                )
            }

        db_update_scheduled_task(
            task_id,
            "Cancelled",
            "Cancelled by user."
        )

        return {
            "success": True,
            "task_id": task_id,
            "message": f"Scheduled task {task_id} cancelled successfully."
        }

    except (ValueError, TypeError):
        return {
            "success": False,
            "error": "A valid task ID is required."
        }

    except Exception as error:
        return {
            "success": False,
            "error": str(error)
        }


# --------------------------------
# RESEARCH TOOL
# --------------------------------

def conduct_research(question, max_sources=3):

    if not isinstance(question, str) or not question.strip():
        return {
            "success": False,
            "error": "A valid research question is required."
        }

    try:

        research_result = collect_research(
            question.strip(),
            max_sources=max_sources
        )

        if not research_result.get("success"):

            return {
                "success": False,
                "stage": "collection",
                "error": research_result.get(
                    "message",
                    "Could not collect research sources."
                ),
                "details": research_result.get("errors", [])
            }

        analysis_result = analyze_research(
            question.strip(),
            research_result
        )

        if not analysis_result.get("success"):

            return {
                "success": False,
                "stage": "analysis",
                "error": analysis_result.get(
                    "error",
                    "Research analysis failed."
                )
            }

        return {
            "success": True,
            "question": question,
            "answer": analysis_result["answer"],
            "sources_analyzed": analysis_result["sources_analyzed"],
            "sources_cited": analysis_result["sources_cited"],
            "sources": analysis_result["sources"],
            "message": "Research completed successfully."
        }

    except Exception as error:

        return {
            "success": False,
            "error": str(error),
            "message": "Research tool encountered an error."
        }


# --------------------------------
# WORKSPACE FILE TOOLS
# --------------------------------

def list_files(path="."):

    directory = resolve_workspace_path(path)

    if not directory.exists():
        return "Directory does not exist."

    if not directory.is_dir():
        return "The specified path is not a directory."

    items = []

    for item in sorted(
        directory.iterdir(),
        key=lambda x: x.name.lower()
    ):

        try:
            item.resolve().relative_to(WORKSPACE.resolve())
        except (ValueError, OSError):
            continue

        items.append({
            "name": item.name,
            "type": "directory" if item.is_dir() else "file"
        })

    return items if items else "This directory is empty."


def read_file(path):

    file_path = resolve_workspace_path(path)

    if not file_path.exists():
        return "File does not exist."

    if not file_path.is_file():
        return "The specified path is not a file."

    validate_text_file(file_path)

    if file_path.stat().st_size > MAX_FILE_SIZE:
        return "File is too large. Maximum supported size is 200 KB."

    try:
        return file_path.read_text(encoding="utf-8")

    except UnicodeDecodeError:
        return "File is not valid UTF-8 text."

    except OSError as error:
        return f"Could not read file: {error}"


def search_files(query, path="."):

    if not query.strip():
        return "Search query cannot be empty."

    directory = resolve_workspace_path(path)

    if not directory.exists() or not directory.is_dir():
        return "Directory does not exist."

    results = []

    for item in directory.rglob("*"):

        try:
            item.resolve().relative_to(WORKSPACE.resolve())
        except (ValueError, OSError):
            continue

        if query.lower() in item.name.lower():

            results.append({
                "name": item.name,
                "path": str(item.relative_to(WORKSPACE)),
                "type": "directory" if item.is_dir() else "file"
            })

            if len(results) >= 50:
                break

    return results if results else (
        f"No files or folders found matching '{query}'."
    )


def create_folder(path):

    folder_path = resolve_workspace_path(path)

    if folder_path.exists():

        if folder_path.is_dir():
            return "Folder already exists."

        return "A file with this name already exists."

    try:
        folder_path.mkdir(parents=True, exist_ok=False)

        return f"Folder '{path}' created successfully."

    except OSError as error:
        return f"Could not create folder: {error}"


def create_file(path, content):

    file_path = resolve_workspace_path(path)

    validate_text_file(file_path)

    if file_path.exists():
        return (
            "File already exists. "
            "Use write_file to replace its contents."
        )

    if not file_path.parent.exists():
        return "Parent directory does not exist. Create the folder first."

    if len(content.encode("utf-8")) > MAX_FILE_SIZE:
        return "Content is too large. Maximum size is 200 KB."

    try:
        with file_path.open("x", encoding="utf-8") as file:
            file.write(content)

        return f"File '{path}' created successfully."

    except FileExistsError:
        return "File already exists."

    except OSError as error:
        return f"Could not create file: {error}"


def write_file(path, content):

    file_path = resolve_workspace_path(path)

    if not file_path.exists():
        return "File does not exist. Use create_file first."

    if not file_path.is_file():
        return "The specified path is not a file."

    validate_text_file(file_path)

    if len(content.encode("utf-8")) > MAX_FILE_SIZE:
        return "Content is too large. Maximum size is 200 KB."

    try:
        file_path.write_text(content, encoding="utf-8")

        return f"File '{path}' updated successfully."

    except OSError as error:
        return f"Could not update file: {error}"


# --------------------------------
# PROJECT ROOT FILE TOOL
# --------------------------------

def create_project_file(path, content):

    file_path = resolve_project_file(path)

    if file_path.exists():
        return "File already exists. It was not overwritten."

    if len(content.encode("utf-8")) > MAX_FILE_SIZE:
        return "Content is too large. Maximum size is 200 KB."

    try:

        with file_path.open("x", encoding="utf-8") as file:
            file.write(content)

        return (
            f"Project file '{file_path.name}' "
            "created successfully."
        )

    except FileExistsError:
        return "File already exists. It was not overwritten."

    except OSError as error:
        return f"Could not create project file: {error}"


# --------------------------------
# TOOL REGISTRY
# --------------------------------

TOOL_REGISTRY = {

    "create_note": {
        "function": create_note,
        "schema": {
            "type": "function",
            "function": {
                "name": "create_note",
                "description": "Create and save a new note.",
                "parameters": {
                    "type": "object",
                    "properties": {
                        "title": {"type": "string"},
                        "content": {"type": "string"}
                    },
                    "required": ["title", "content"]
                }
            }
        }
    },

    "read_notes": {
        "function": read_notes,
        "schema": {
            "type": "function",
            "function": {
                "name": "read_notes",
                "description": "Retrieve all saved notes.",
                "parameters": {
                    "type": "object",
                    "properties": {},
                    "required": []
                }
            }
        }
    },

    "get_current_time": {
        "function": get_current_time,
        "schema": {
            "type": "function",
            "function": {
                "name": "get_current_time",
                "description": "Get the current local date and time.",
                "parameters": {
                    "type": "object",
                    "properties": {},
                    "required": []
                }
            }
        }
    },

    "create_script": {
        "function": create_script,
        "schema": {
            "type": "function",
            "function": {
                "name": "create_script",
                "description": "Save a generated script.",
                "parameters": {
                    "type": "object",
                    "properties": {
                        "idea": {"type": "string"},
                        "version": {"type": "string"},
                        "content": {"type": "string"}
                    },
                    "required": ["idea", "version", "content"]
                }
            }
        }
    },

    "read_scripts": {
        "function": read_scripts,
        "schema": {
            "type": "function",
            "function": {
                "name": "read_scripts",
                "description": "Retrieve all saved scripts.",
                "parameters": {
                    "type": "object",
                    "properties": {},
                    "required": []
                }
            }
        }
    },

    "conduct_research": {
        "function": conduct_research,
        "schema": {
            "type": "function",
            "function": {
                "name": "conduct_research",
                "description": (
                    "Research a topic or question using web search, "
                    "webpage extraction and AI analysis. Returns a "
                    "structured report with source links. Use this "
                    "when the user asks to research, investigate, "
                    "compare or find detailed information about a topic."
                ),
                "parameters": {
                    "type": "object",
                    "properties": {
                        "question": {
                            "type": "string",
                            "description": "The complete research question."
                        },
                        "max_sources": {
                            "type": "integer",
                            "description": "Number of webpages to analyze, from 1 to 5."
                        }
                    },
                    "required": ["question"]
                }
            }
        }
    },

    "schedule_task": {
        "function": schedule_task,
        "schema": {
            "type": "function",
            "function": {
                "name": "schedule_task",
                "description": (
                    "Schedule an instruction for future execution. "
                    "Use an ISO 8601 date and time. Only schedule "
                    "when the user has specified or confirmed the time."
                ),
                "parameters": {
                    "type": "object",
                    "properties": {
                        "instruction": {
                            "type": "string",
                            "description": "The task the agent should execute later."
                        },
                        "scheduled_at": {
                            "type": "string",
                            "description": "Future date and time in ISO 8601 format, for example 2026-12-01T10:00:00."
                        }
                    },
                    "required": ["instruction", "scheduled_at"]
                }
            }
        }
    },

    "list_scheduled_tasks": {
        "function": list_scheduled_tasks,
        "schema": {
            "type": "function",
            "function": {
                "name": "list_scheduled_tasks",
                "description": "List all scheduled tasks and their current statuses.",
                "parameters": {
                    "type": "object",
                    "properties": {},
                    "required": []
                }
            }
        }
    },

    "cancel_scheduled_task": {
        "function": cancel_scheduled_task,
        "schema": {
            "type": "function",
            "function": {
                "name": "cancel_scheduled_task",
                "description": "Cancel a scheduled task that has not started executing. Requires its task ID.",
                "parameters": {
                    "type": "object",
                    "properties": {
                        "task_id": {
                            "type": "integer",
                            "description": "ID of the scheduled task to cancel."
                        }
                    },
                    "required": ["task_id"]
                }
            }
        }
    },

    "list_files": {
        "function": list_files,
        "schema": {
            "type": "function",
            "function": {
                "name": "list_files",
                "description": "List files and folders inside the workspace.",
                "parameters": {
                    "type": "object",
                    "properties": {
                        "path": {"type": "string"}
                    },
                    "required": []
                }
            }
        }
    },

    "read_file": {
        "function": read_file,
        "schema": {
            "type": "function",
            "function": {
                "name": "read_file",
                "description": "Read a supported text file inside the workspace.",
                "parameters": {
                    "type": "object",
                    "properties": {
                        "path": {"type": "string"}
                    },
                    "required": ["path"]
                }
            }
        }
    },

    "search_files": {
        "function": search_files,
        "schema": {
            "type": "function",
            "function": {
                "name": "search_files",
                "description": "Search for files and folders inside the workspace.",
                "parameters": {
                    "type": "object",
                    "properties": {
                        "query": {"type": "string"},
                        "path": {"type": "string"}
                    },
                    "required": ["query"]
                }
            }
        }
    },

    "create_folder": {
        "function": create_folder,
        "schema": {
            "type": "function",
            "function": {
                "name": "create_folder",
                "description": "Create folders inside the workspace, including nested folders.",
                "parameters": {
                    "type": "object",
                    "properties": {
                        "path": {"type": "string"}
                    },
                    "required": ["path"]
                }
            }
        }
    },

    "create_file": {
        "function": create_file,
        "schema": {
            "type": "function",
            "function": {
                "name": "create_file",
                "description": "Create a new text file inside the workspace without overwriting existing files.",
                "parameters": {
                    "type": "object",
                    "properties": {
                        "path": {"type": "string"},
                        "content": {"type": "string"}
                    },
                    "required": ["path", "content"]
                }
            }
        }
    },

    "write_file": {
        "function": write_file,
        "schema": {
            "type": "function",
            "function": {
                "name": "write_file",
                "description": "Replace the contents of an existing text file inside the workspace.",
                "parameters": {
                    "type": "object",
                    "properties": {
                        "path": {"type": "string"},
                        "content": {"type": "string"}
                    },
                    "required": ["path", "content"]
                }
            }
        }
    },

    "create_project_file": {
        "function": create_project_file,
        "schema": {
            "type": "function",
            "function": {
                "name": "create_project_file",
                "description": "Create a new .txt file directly inside the main automation-agent project folder. Does not overwrite existing files or access protected project files.",
                "parameters": {
                    "type": "object",
                    "properties": {
                        "path": {
                            "type": "string",
                            "description": "Filename such as automation.txt."
                        },
                        "content": {
                            "type": "string",
                            "description": "Text to write into the new file."
                        }
                    },
                    "required": ["path", "content"]
                }
            }
        }
    },

    # --------------------------------
    # GOOGLE CALENDAR TOOLS
    # --------------------------------

    "calendar_list_calendars": {
        "function": calendar_list_calendars,
        "schema": {
            "type": "function",
            "function": {
                "name": "calendar_list_calendars",
                "description": "List the user's available Google Calendars.",
                "parameters": {
                    "type": "object",
                    "properties": {},
                    "required": []
                }
            }
        }
    },

    "calendar_list_events": {
        "function": calendar_list_events,
        "schema": {
            "type": "function",
            "function": {
                "name": "calendar_list_events",
                "description": "List calendar events. Use startTime and endTime when the user specifies a date range.",
                "parameters": {
                    "type": "object",
                    "properties": {
                        "calendarId": {"type": "string"},
                        "startTime": {"type": "string"},
                        "endTime": {"type": "string"},
                        "pageSize": {"type": "integer"},
                        "timeZone": {"type": "string"}
                    },
                    "required": []
                }
            }
        }
    },

    "calendar_search_events": {
        "function": calendar_search_events,
        "schema": {
            "type": "function",
            "function": {
                "name": "calendar_search_events",
                "description": "Search calendar events by keywords or event details.",
                "parameters": {
                    "type": "object",
                    "properties": {
                        "query": {"type": "string"},
                        "pageSize": {"type": "integer"}
                    },
                    "required": ["query"]
                }
            }
        }
    },

    "calendar_get_event": {
        "function": calendar_get_event,
        "schema": {
            "type": "function",
            "function": {
                "name": "calendar_get_event",
                "description": "Retrieve the details of a specific calendar event using its event ID.",
                "parameters": {
                    "type": "object",
                    "properties": {
                        "eventId": {"type": "string"},
                        "calendarId": {"type": "string"}
                    },
                    "required": ["eventId"]
                }
            }
        }
    },

    "calendar_create_event": {
        "function": calendar_create_event,
        "schema": {
            "type": "function",
            "function": {
                "name": "calendar_create_event",
                "description": "Create a Google Calendar event. Only create events when the user requests it. Never invent missing dates or times; ask the user first.",
                "parameters": {
                    "type": "object",
                    "properties": {
                        "summary": {"type": "string"},
                        "startTime": {"type": "string"},
                        "endTime": {"type": "string"},
                        "description": {"type": "string"},
                        "location": {"type": "string"},
                        "calendarId": {"type": "string"},
                        "timeZone": {"type": "string"},
                        "attendeeEmails": {
                            "type": "array",
                            "items": {"type": "string"}
                        },
                        "addGoogleMeetUrl": {"type": "boolean"},
                        "allDay": {"type": "boolean"}
                    },
                    "required": ["summary", "startTime", "endTime"]
                }
            }
        }
    },

    "calendar_update_event": {
        "function": calendar_update_event,
        "schema": {
            "type": "function",
            "function": {
                "name": "calendar_update_event",
                "description": "Update an existing calendar event. Only make changes explicitly requested by the user.",
                "parameters": {
                    "type": "object",
                    "properties": {
                        "eventId": {"type": "string"},
                        "summary": {"type": "string"},
                        "startTime": {"type": "string"},
                        "endTime": {"type": "string"},
                        "description": {"type": "string"},
                        "location": {"type": "string"},
                        "calendarId": {"type": "string"},
                        "timeZone": {"type": "string"}
                    },
                    "required": ["eventId"]
                }
            }
        }
    },

    "calendar_delete_event": {
        "function": calendar_delete_event,
        "schema": {
            "type": "function",
            "function": {
                "name": "calendar_delete_event",
                "description": "Delete a specific Google Calendar event. Only do this when the user explicitly asks to delete or cancel that event. Identify the correct event first.",
                "parameters": {
                    "type": "object",
                    "properties": {
                        "eventId": {"type": "string"},
                        "calendarId": {"type": "string"}
                    },
                    "required": ["eventId"]
                }
            }
        }
    },

    "calendar_suggest_time": {
        "function": calendar_suggest_time,
        "schema": {
            "type": "function",
            "function": {
                "name": "calendar_suggest_time",
                "description": "Suggest meeting times based on attendee availability within a specified date and time range.",
                "parameters": {
                    "type": "object",
                    "properties": {
                        "attendeeEmails": {
                            "type": "array",
                            "items": {"type": "string"}
                        },
                        "startTime": {"type": "string"},
                        "endTime": {"type": "string"},
                        "durationMinutes": {"type": "integer"},
                        "timeZone": {"type": "string"}
                    },
                    "required": [
                        "attendeeEmails",
                        "startTime",
                        "endTime"
                    ]
                }
            }
        }
    },

    "calendar_respond_to_event": {
        "function": calendar_respond_to_event,
        "schema": {
            "type": "function",
            "function": {
                "name": "calendar_respond_to_event",
                "description": "Accept, decline or tentatively accept a calendar invitation when explicitly requested by the user.",
                "parameters": {
                    "type": "object",
                    "properties": {
                        "eventId": {"type": "string"},
                        "responseStatus": {
                            "type": "string",
                            "enum": ["accepted", "declined", "tentative"]
                        },
                        "calendarId": {"type": "string"},
                        "responseComment": {"type": "string"}
                    },
                    "required": ["eventId", "responseStatus"]
                }
            }
        }
    }

}


# --------------------------------
# EXPORTS
# --------------------------------

tools = [
    item["schema"]
    for item in TOOL_REGISTRY.values()
]

available_functions = {
    name: item["function"]
    for name, item in TOOL_REGISTRY.items()
}
