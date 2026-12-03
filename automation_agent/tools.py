
from datetime import datetime

from .calendar_tools import (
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

from .playwright_tools import (
    browser_navigate,
    browser_snapshot,
    browser_click,
    browser_type,
    browser_fill_form,
    browser_press_key,
    browser_tabs,
    browser_wait_for,
    browser_hover,
    browser_select_option,
    browser_take_screenshot
)

from .database import (
    save_note,
    fetch_notes,
    save_content_idea as db_save_content_idea,
    fetch_content_ideas as db_fetch_content_ideas,
    save_script,
    fetch_scripts,
    create_scheduled_task as db_create_scheduled_task,
    fetch_scheduled_tasks as db_fetch_scheduled_tasks,
    update_scheduled_task as db_update_scheduled_task
)
from .drive_tools import (
    drive_search_files,
    drive_copy_file,
    drive_download_file_content,
    drive_get_file_metadata,
    drive_get_file_permissions,
    drive_get_shared_drive_metadata,
    drive_list_shared_drives,
    drive_list_file_revisions,
    drive_list_recent_files,
    drive_read_file_content,
    drive_request_access,
    drive_create_folder,
    drive_create_file,
    drive_move_file,
    drive_move_files,
    drive_upload_file_revision,
    drive_trash_file
)
from .google_workspace_tools import (
    docs_read_doc,
    docs_update_doc,
    sheets_get_spreadsheet,
    sheets_get_values,
    sheets_update_spreadsheet,
    sheets_update_values,
    sheets_update_formulas,
    sheets_insert_dimension,
    sheets_copy_sheet_to_another_spreadsheet,
    sheets_batch_clear_values,
    sheets_append_values,
)

from .research import research_web as collect_research
from .research_analyzer import analyze_research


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
# CONTENT IDEA TOOLS
# --------------------------------

def save_content_idea(idea, platform=None, category=None):

    if not isinstance(idea, str) or not idea.strip():
        return {
            "success": False,
            "error": "A content idea is required."
        }

    idea_id = db_save_content_idea(
        idea.strip(),
        platform.strip() if isinstance(platform, str) and platform.strip() else None,
        category.strip() if isinstance(category, str) and category.strip() else None
    )

    return {
        "success": True,
        "id": idea_id,
        "idea": idea.strip(),
        "platform": platform.strip() if isinstance(platform, str) and platform.strip() else None,
        "category": category.strip() if isinstance(category, str) and category.strip() else None,
        "message": "Content idea saved successfully."
    }


def find_content_ideas(query=None):

    ideas = db_fetch_content_ideas(query)

    return {
        "success": True,
        "query": query,
        "ideas": [
            {
                "id": idea[0],
                "idea": idea[1],
                "platform": idea[2],
                "category": idea[3],
                "created_at": idea[4]
            }
            for idea in ideas
        ],
        "message": (
            f"Found {len(ideas)} content idea(s)."
            if ideas
            else "No matching content ideas found."
        )
    }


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

    "drive_search_files": {
        "function": drive_search_files,
        "schema": {
            "type": "function",
            "function": {
                "name": "drive_search_files",
                "description": (
                    "Search Google Drive using its query language. Use "
                    "title contains 'name' to find a file or folder by name. "
                    "For a specifically named file, include the most distinctive "
                    "part of its title in this title clause. Results may include "
                    "files shared by other people; never open a result whose title "
                    "does not match the user's requested document. If no matching "
                    "title is found, stop and ask instead of broadening the search "
                    "to unrelated full-text or owner queries. "
                    "To search only inside a folder, first find the folder ID, "
                    "then include parentId = 'FOLDER_ID' in the query. Use "
                    "mimeType to filter by file type. Search results contain "
                    "metadata only, not document content."
                ),
                "parameters": {
                    "type": "object",
                    "properties": {
                        "query": {"type": "string"},
                        "pageSize": {"type": "integer"},
                        "pageToken": {"type": "string"}
                    },
                    "required": ["query"]
                }
            }
        }
    },

    "drive_copy_file": {
        "function": drive_copy_file,
        "schema": {
            "type": "function",
            "function": {
                "name": "drive_copy_file",
                "description": (
                    "Copy a Google Drive file. Only copy when the user "
                    "explicitly asks for a copy. Optional parentId chooses "
                    "the destination folder and title sets the new name."
                ),
                "parameters": {
                    "type": "object",
                    "properties": {
                        "fileId": {"type": "string"},
                        "parentId": {"type": "string"},
                        "title": {"type": "string"},
                        "pregeneratedId": {"type": "string"}
                    },
                    "required": ["fileId"]
                }
            }
        }
    },

    "drive_download_file_content": {
        "function": drive_download_file_content,
        "schema": {
            "type": "function",
            "function": {
                "name": "drive_download_file_content",
                "description": (
                    "Download a Google Drive file or export a Google "
                    "Workspace file version. Use only when the user asks "
                    "for a download or a specific revision. Returned content "
                    "is sent to the configured Groq model."
                ),
                "parameters": {
                    "type": "object",
                    "properties": {
                        "fileId": {"type": "string"},
                        "exportMimeType": {"type": "string"},
                        "revisionId": {"type": "string"}
                    },
                    "required": ["fileId"]
                }
            }
        }
    },

    "drive_get_file_metadata": {
        "function": drive_get_file_metadata,
        "schema": {
            "type": "function",
            "function": {
                "name": "drive_get_file_metadata",
                "description": "Get metadata for a Google Drive file by ID, excluding content snippets by default.",
                "parameters": {
                    "type": "object",
                    "properties": {
                        "fileId": {"type": "string"},
                        "excludeContentSnippets": {"type": "boolean"},
                        "includeExternalityState": {"type": "boolean"},
                        "includeRichMetadata": {"type": "boolean"}
                    },
                    "required": ["fileId"]
                }
            }
        }
    },

    "drive_get_file_permissions": {
        "function": drive_get_file_permissions,
        "schema": {
            "type": "function",
            "function": {
                "name": "drive_get_file_permissions",
                "description": "List permissions for a Google Drive file. This does not change sharing settings.",
                "parameters": {
                    "type": "object",
                    "properties": {"fileId": {"type": "string"}},
                    "required": ["fileId"]
                }
            }
        }
    },

    "drive_request_access": {
        "function": drive_request_access,
        "schema": {
            "type": "function",
            "function": {
                "name": "drive_request_access",
                "description": (
                    "Request reader, commenter, or writer access to a Drive "
                    "file. This sends an access request to the owner, so only "
                    "do it when the user explicitly asks."
                ),
                "parameters": {
                    "type": "object",
                    "properties": {
                        "fileId": {"type": "string"},
                        "role": {
                            "type": "string",
                            "enum": ["reader", "commenter", "writer"]
                        },
                        "emailMessage": {"type": "string"}
                    },
                    "required": ["fileId", "role"]
                }
            }
        }
    },

    "drive_get_shared_drive_metadata": {
        "function": drive_get_shared_drive_metadata,
        "schema": {
            "type": "function",
            "function": {
                "name": "drive_get_shared_drive_metadata",
                "description": "Get metadata for a Google shared drive by its ID.",
                "parameters": {
                    "type": "object",
                    "properties": {"sharedDriveId": {"type": "string"}},
                    "required": ["sharedDriveId"]
                }
            }
        }
    },

    "drive_list_shared_drives": {
        "function": drive_list_shared_drives,
        "schema": {
            "type": "function",
            "function": {
                "name": "drive_list_shared_drives",
                "description": "Search for shared drives by name and paginate through results.",
                "parameters": {
                    "type": "object",
                    "properties": {
                        "query": {"type": "string"},
                        "pageSize": {"type": "integer"},
                        "pageToken": {"type": "string"}
                    },
                    "required": []
                }
            }
        }
    },

    "drive_list_file_revisions": {
        "function": drive_list_file_revisions,
        "schema": {
            "type": "function",
            "function": {
                "name": "drive_list_file_revisions",
                "description": "List available revisions for a Google Drive file by ID.",
                "parameters": {
                    "type": "object",
                    "properties": {"fileId": {"type": "string"}},
                    "required": ["fileId"]
                }
            }
        }
    },

    "drive_upload_file_revision": {
        "function": drive_upload_file_revision,
        "schema": {
            "type": "function",
            "function": {
                "name": "drive_upload_file_revision",
                "description": (
                    "Upload a new content revision for an existing Drive blob "
                    "file. Only do this when the user explicitly asks to replace "
                    "or update file contents. Requires exactly one of textContent "
                    "or base64Content and the matching contentMimeType. Use an "
                    "etag only if it came unchanged from a previous Drive result."
                ),
                "parameters": {
                    "type": "object",
                    "properties": {
                        "fileId": {"type": "string"},
                        "contentMimeType": {"type": "string"},
                        "textContent": {"type": "string"},
                        "base64Content": {"type": "string"},
                        "etag": {"type": "string"}
                    },
                    "required": ["fileId", "contentMimeType"]
                }
            }
        }
    },

    "drive_list_recent_files": {
        "function": drive_list_recent_files,
        "schema": {
            "type": "function",
            "function": {
                "name": "drive_list_recent_files",
                "description": "List recently changed or accessed Drive files, returning metadata without content snippets.",
                "parameters": {
                    "type": "object",
                    "properties": {
                        "orderBy": {"type": "string"},
                        "pageSize": {"type": "integer"},
                        "pageToken": {"type": "string"}
                    },
                    "required": []
                }
            }
        }
    },

    "drive_trash_file": {
        "function": drive_trash_file,
        "schema": {
            "type": "function",
            "function": {
                "name": "drive_trash_file",
                "description": (
                    "Move a Google Drive file to Trash. Destructive: only "
                    "use when the user explicitly identifies the file and "
                    "asks to delete or trash it. Never infer this from vague "
                    "cleanup instructions. Google approval choices are shown "
                    "in chat when required."
                ),
                "parameters": {
                    "type": "object",
                    "properties": {"fileId": {"type": "string"}},
                    "required": ["fileId"]
                }
            }
        }
    },

    "drive_read_file_content": {
        "function": drive_read_file_content,
        "schema": {
            "type": "function",
            "function": {
                "name": "drive_read_file_content",
                "description": (
                    "Read the text content of a supported Google Drive file. "
                    "Use only when the user asks about its contents or when "
                    "content is necessary to fulfill an explicit file task. "
                    "The returned content is sent to the configured Groq model."
                ),
                "parameters": {
                    "type": "object",
                    "properties": {
                        "fileId": {"type": "string"},
                        "includeComments": {"type": "boolean"}
                    },
                    "required": ["fileId"]
                }
            }
        }
    },

    "drive_create_folder": {
        "function": drive_create_folder,
        "schema": {
            "type": "function",
            "function": {
                "name": "drive_create_folder",
                "description": (
                    "Create a folder in Google Drive. Only do this when "
                    "the user explicitly asks to create or organize folders. "
                    "Omit parentId to create it in My Drive root."
                ),
                "parameters": {
                    "type": "object",
                    "properties": {
                        "name": {"type": "string"},
                        "parentId": {"type": "string"}
                    },
                    "required": ["name"]
                }
            }
        }
    },

    "drive_create_file": {
        "function": drive_create_file,
        "schema": {
            "type": "function",
            "function": {
                "name": "drive_create_file",
                "description": (
                    "Create a file in Google Drive. For a native Google Doc, "
                    "set contentMimeType to application/vnd.google-apps.document; "
                    "for a Sheet or Slides file, use its corresponding Google MIME "
                    "type. Set parentId to create it inside an existing folder. "
                    "Use textContent or base64Content only when content is requested. "
                    "Only create files when the user explicitly asks."
                ),
                "parameters": {
                    "type": "object",
                    "properties": {
                        "title": {"type": "string"},
                        "contentMimeType": {"type": "string"},
                        "parentId": {"type": "string"},
                        "textContent": {"type": "string"},
                        "base64Content": {"type": "string"},
                        "disableConversionToGoogleType": {"type": "boolean"},
                        "inheritedPermissionsDisabled": {"type": "boolean"},
                        "pregeneratedId": {"type": "string"}
                    },
                    "required": ["title"]
                }
            }
        }
    },

    "drive_move_file": {
        "function": drive_move_file,
        "schema": {
            "type": "function",
            "function": {
                "name": "drive_move_file",
                "description": (
                    "Move a Google Drive file into a destination folder. "
                    "Only move files when explicitly requested and when the "
                    "destination folder is unambiguous. Never use to delete "
                    "or overwrite files."
                ),
                "parameters": {
                    "type": "object",
                    "properties": {
                        "fileId": {"type": "string"},
                        "parentId": {"type": "string"}
                    },
                    "required": ["fileId", "parentId"]
                }
            }
        }
    },

    "drive_move_files": {
        "function": drive_move_files,
        "schema": {
            "type": "function",
            "function": {
                "name": "drive_move_files",
                "description": (
                    "Move multiple Google Drive files to the same folder in "
                    "one agent tool call. Use only after the user explicitly "
                    "requests moving these files and the destination folder ID "
                    "is known. Google may pause individual moves for approval; "
                    "report partial success accurately."
                ),
                "parameters": {
                    "type": "object",
                    "properties": {
                        "fileIds": {
                            "type": "array",
                            "items": {"type": "string"},
                            "description": "IDs of files to move, up to 100."
                        },
                        "parentId": {
                            "type": "string",
                            "description": "Destination Google Drive folder ID."
                        }
                    },
                    "required": ["fileIds", "parentId"]
                }
            }
        }
    },

    "save_content_idea": {
        "function": save_content_idea,
        "schema": {
            "type": "function",
            "function": {
                "name": "save_content_idea",
                "description": (
                    "Save a content creation idea for future use. Use this "
                    "for video, post, campaign, or other content ideas; "
                    "use create_note for general notes. Capture platform "
                    "or category only when the user provided it."
                ),
                "parameters": {
                    "type": "object",
                    "properties": {
                        "idea": {
                            "type": "string",
                            "description": "The content idea to save."
                        },
                        "platform": {
                            "type": "string",
                            "description": "Optional platform, such as YouTube or Instagram."
                        },
                        "category": {
                            "type": "string",
                            "description": "Optional content category or topic."
                        }
                    },
                    "required": ["idea"]
                }
            }
        }
    },

    "find_content_ideas": {
        "function": find_content_ideas,
        "schema": {
            "type": "function",
            "function": {
                "name": "find_content_ideas",
                "description": (
                    "Search saved content creation ideas by words in the "
                    "idea, platform, or category. Omit query to list all "
                    "saved ideas. Use when the user asks to find, recall, "
                    "or list content ideas."
                ),
                "parameters": {
                    "type": "object",
                    "properties": {
                        "query": {
                            "type": "string",
                            "description": "Optional words to search for."
                        }
                    },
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
                    "only when the user explicitly asks to research, "
                    "investigate, compare or find detailed information "
                    "about a topic. Do not use it for ordinary calendar "
                    "operations, note creation, task scheduling or other "
                    "actions when the user has provided the necessary "
                    "information. Do not research an event merely because "
                    "its name is unfamiliar."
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
                "description": (
                    "List calendar events. Use startTime and endTime "
                    "when the user specifies a date range. Defaults "
                    "to Asia/Kolkata when no timezone is supplied."
                ),
                "parameters": {
                    "type": "object",
                    "properties": {
                        "calendarId": {"type": "string"},
                        "startTime": {"type": "string"},
                        "endTime": {"type": "string"},
                        "pageSize": {"type": "integer"},
                        "timeZone": {
                            "type": "string",
                            "description": (
                                "Optional IANA timezone. Defaults to "
                                "Asia/Kolkata when omitted."
                            )
                        }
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
                "description": (
                    "Create a Google Calendar event. Only create events "
                    "when the user requests it. Required details are "
                    "summary, startTime and endTime. Use Asia/Kolkata "
                    "as the default timezone when the user does not "
                    "specify another timezone. Do not ask the user for "
                    "a timezone when the default is sufficient. Use "
                    "valid IANA timezone identifiers. Do not research "
                    "events or movie details when the user has already "
                    "provided the scheduling information. Ask only for "
                    "essential missing details such as date, start time "
                    "or duration."
                ),
                "parameters": {
                    "type": "object",
                    "properties": {
                        "summary": {"type": "string"},
                        "startTime": {"type": "string"},
                        "endTime": {"type": "string"},
                        "description": {"type": "string"},
                        "location": {"type": "string"},
                        "calendarId": {"type": "string"},
                        "timeZone": {
                            "type": "string",
                            "description": (
                                "Optional IANA timezone. Use "
                                "Asia/Kolkata by default. Only provide "
                                "another timezone if the user explicitly "
                                "specifies one."
                            )
                        },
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
                "description": (
                    "Update an existing calendar event. Only make "
                    "changes explicitly requested by the user. "
                    "Defaults to Asia/Kolkata when no timezone is supplied."
                ),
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
                "description": "Delete a specific calendar event. Only do this when the user explicitly asks to delete or cancel that event. Identify the correct event first.",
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
                "description": (
                    "Suggest meeting times based on attendee availability "
                    "within a specified date and time range. Defaults to "
                    "Asia/Kolkata when no timezone is supplied."
                ),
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
# GOOGLE DOCS AND SHEETS TOOLS
# --------------------------------

def register_workspace_tool(name, function, description, properties, required):
    TOOL_REGISTRY[name] = {
        "function": function,
        "schema": {
            "type": "function",
            "function": {
                "name": name,
                "description": description,
                "parameters": {
                    "type": "object",
                    "properties": properties,
                    "required": required,
                },
            },
        },
    }


register_workspace_tool(
    "docs_read_doc",
    docs_read_doc,
    "Read a Google Doc's text and structure by document ID. Use this instead of downloading or exporting a native Google Doc.",
    {
        "documentId": {"type": "string"},
        "commentsIncluded": {"type": "boolean"},
    },
    ["documentId"],
)
register_workspace_tool(
    "docs_update_doc",
    docs_update_doc,
    "Apply Google Docs batchUpdate requests to a document. Only change document content or formatting when the user explicitly requests it; Google may require approval.",
    {
        "documentId": {"type": "string"},
        "requests": {"type": "array", "items": {"type": "object"}},
        "writeControl": {"type": "object"},
    },
    ["documentId", "requests"],
)
register_workspace_tool(
    "sheets_get_spreadsheet",
    sheets_get_spreadsheet,
    "Get Google Sheets spreadsheet metadata, sheet names, and optionally selected grid data.",
    {
        "spreadsheetId": {"type": "string"},
        "includeGridData": {"type": "boolean"},
        "fields": {"type": "array", "items": {"type": "string"}},
        "ranges": {"type": "array", "items": {"type": "string"}},
        "commentsIncluded": {"type": "boolean"},
    },
    ["spreadsheetId"],
)
register_workspace_tool(
    "sheets_get_values",
    sheets_get_values,
    "Read cell values from a Google Sheet using an A1 or R1C1 range, such as Sheet1!A1:C20.",
    {
        "spreadsheetId": {"type": "string"},
        "range": {"type": "string"},
    },
    ["spreadsheetId", "range"],
)
register_workspace_tool(
    "sheets_update_spreadsheet",
    sheets_update_spreadsheet,
    "Apply Google Sheets batchUpdate requests for spreadsheet structure, formatting, rows, columns, or other supported spreadsheet changes. Only modify a sheet when the user explicitly requests it; Google may require approval.",
    {
        "spreadsheetId": {"type": "string"},
        "requests": {"type": "array", "items": {"type": "object"}},
        "writeControl": {"type": "object"},
    },
    ["spreadsheetId", "requests"],
)
register_workspace_tool(
    "sheets_update_values",
    sheets_update_values,
    "Write a two-dimensional array of values to a Google Sheet range. Only write values when the user explicitly requests it; Google may require approval.",
    {
        "spreadsheetId": {"type": "string"},
        "range": {"type": "string"},
        "values": {"type": "array", "items": {"type": "array"}},
    },
    ["spreadsheetId", "range", "values"],
)
register_workspace_tool(
    "sheets_update_formulas",
    sheets_update_formulas,
    "Set formulas in a Google Sheet range. Only write formulas when the user explicitly requests it; Google may require approval.",
    {
        "spreadsheetId": {"type": "string"},
        "range": {"type": "string"},
        "formulas": {
            "type": "array",
            "items": {"type": "array", "items": {"type": "string"}},
        },
    },
    ["spreadsheetId", "range", "formulas"],
)
register_workspace_tool(
    "sheets_insert_dimension",
    sheets_insert_dimension,
    "Insert rows or columns into a Google Sheet at zero-based indexes. Only make structural changes when the user explicitly requests them; Google may require approval.",
    {
        "spreadsheetId": {"type": "string"},
        "sheetId": {"type": "integer"},
        "dimension": {"type": "string", "enum": ["ROWS", "COLUMNS"]},
        "startIndex": {"type": "integer"},
        "endIndex": {"type": "integer"},
        "inheritFromBefore": {"type": "boolean"},
    },
    ["spreadsheetId", "sheetId", "dimension", "startIndex", "endIndex"],
)
register_workspace_tool(
    "sheets_copy_sheet_to_another_spreadsheet",
    sheets_copy_sheet_to_another_spreadsheet,
    "Copy one sheet tab into another spreadsheet. Only copy when the user explicitly requests it; Google may require approval.",
    {
        "spreadsheetId": {"type": "string"},
        "sheetId": {"type": "integer"},
        "destinationSpreadsheetId": {"type": "string"},
    },
    ["spreadsheetId", "sheetId", "destinationSpreadsheetId"],
)
register_workspace_tool(
    "sheets_batch_clear_values",
    sheets_batch_clear_values,
    "Clear values from one or more Google Sheet ranges. Destructive: only clear data when the user explicitly requests it; Google may require approval.",
    {
        "spreadsheetId": {"type": "string"},
        "ranges": {"type": "array", "items": {"type": "string"}},
    },
    ["spreadsheetId", "ranges"],
)
register_workspace_tool(
    "sheets_append_values",
    sheets_append_values,
    "Append rows of values after the last row in a Google Sheet table. Only append when the user explicitly requests it; Google may require approval.",
    {
        "spreadsheetId": {"type": "string"},
        "range": {"type": "string"},
        "values": {"type": "array", "items": {"type": "array"}},
    },
    ["spreadsheetId", "range", "values"],
)


# --------------------------------
# PLAYWRIGHT BROWSER TOOLS
# --------------------------------

def register_browser_tool(
    name,
    function,
    description,
    properties,
    required=None
):

    TOOL_REGISTRY[name] = {
        "function": function,
        "schema": {
            "type": "function",
            "function": {
                "name": name,
                "description": description,
                "parameters": {
                    "type": "object",
                    "properties": properties,
                    "required": required or []
                }
            }
        }
    }


register_browser_tool(
    "browser_navigate",
    browser_navigate,
    (
        "Navigate to a website using its full URL. "
        "For website tasks, navigate first and then inspect the page "
        "with one browser_snapshot call."
    ),
    {
        "url": {
            "type": "string",
            "description": "Full website URL."
        }
    },
    ["url"]
)


register_browser_tool(
    "browser_snapshot",
    browser_snapshot,
    (
        "Inspect the current webpage and extract its content. "
        "Call once after navigation. The browser snapshot uses "
        "depth 4 by default. Do not repeatedly call snapshots "
        "with increasing depths. If you need a specific section, "
        "use the target parameter to focus on that section."
    ),
    {
        "target": {"type": "string"},
        "filename": {"type": "string"},
        "boxes": {"type": "boolean"}
    }
)


register_browser_tool(
    "browser_click",
    browser_click,
    "Click an element using its exact target reference from the latest page snapshot.",
    {
        "target": {"type": "string"},
        "element": {"type": "string"},
        "doubleClick": {"type": "boolean"},
        "button": {
            "type": "string",
            "enum": ["left", "right", "middle"]
        },
        "modifiers": {
            "type": "array",
            "items": {
                "type": "string",
                "enum": [
                    "Alt",
                    "Control",
                    "ControlOrMeta",
                    "Meta",
                    "Shift"
                ]
            }
        }
    },
    ["target"]
)


register_browser_tool(
    "browser_type",
    browser_type,
    "Type text into an editable webpage element using its exact target reference.",
    {
        "target": {"type": "string"},
        "text": {"type": "string"},
        "element": {"type": "string"},
        "submit": {"type": "boolean"},
        "slowly": {"type": "boolean"}
    },
    ["target", "text"]
)


register_browser_tool(
    "browser_fill_form",
    browser_fill_form,
    "Fill multiple webpage form fields using their target references.",
    {
        "fields": {
            "type": "array",
            "items": {
                "type": "object",
                "properties": {
                    "target": {"type": "string"},
                    "name": {"type": "string"},
                    "type": {
                        "type": "string",
                        "enum": [
                            "textbox",
                            "checkbox",
                            "radio",
                            "combobox",
                            "slider"
                        ]
                    },
                    "value": {"type": "string"}
                },
                "required": [
                    "target",
                    "name",
                    "type",
                    "value"
                ],
                "additionalProperties": False
            }
        }
    },
    ["fields"]
)


register_browser_tool(
    "browser_press_key",
    browser_press_key,
    "Press a keyboard key while interacting with the current webpage.",
    {
        "key": {"type": "string"}
    },
    ["key"]
)


register_browser_tool(
    "browser_tabs",
    browser_tabs,
    "List, create, close or select browser tabs.",
    {
        "action": {
            "type": "string",
            "enum": ["list", "new", "close", "select"]
        },
        "index": {"type": "number"},
        "url": {"type": "string"},
        "isolatedContext": {"type": "string"}
    },
    ["action"]
)


register_browser_tool(
    "browser_wait_for",
    browser_wait_for,
    (
        "Wait for genuinely dynamic webpage content to appear or disappear, "
        "or wait for a specified number of seconds. Do not use this tool "
        "to check whether ordinary static text exists on a page. "
        "Use browser_snapshot to inspect page content instead. "
        "Only wait when a previous browser action requires time "
        "for a dynamic change to complete."
    ),
    {
        "time": {"type": "number"},
        "text": {"type": "string"},
        "textGone": {"type": "string"}
    }
)


register_browser_tool(
    "browser_hover",
    browser_hover,
    "Hover over an element using its target reference.",
    {
        "target": {"type": "string"},
        "element": {"type": "string"}
    },
    ["target"]
)


register_browser_tool(
    "browser_select_option",
    browser_select_option,
    "Select one or more options from a webpage dropdown.",
    {
        "target": {"type": "string"},
        "values": {
            "type": "array",
            "items": {"type": "string"}
        },
        "element": {"type": "string"}
    },
    ["target", "values"]
)


register_browser_tool(
    "browser_take_screenshot",
    browser_take_screenshot,
    "Take a screenshot of the current webpage.",
    {
        "scale": {
            "type": "string",
            "enum": ["css", "device"]
        },
        "element": {"type": "string"},
        "target": {"type": "string"},
        "type": {
            "type": "string",
            "enum": ["png", "jpeg", "webp"]
        },
        "filename": {"type": "string"},
        "fullPage": {"type": "boolean"}
    },
    ["scale"]
)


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
        
