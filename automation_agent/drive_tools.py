import asyncio
import contextvars
import threading
import time
import uuid

import httpx2
from dotenv import load_dotenv
from google.auth.transport.requests import Request
from google.oauth2.credentials import Credentials
from mcp import Client
from mcp.client.streamable_http import streamable_http_client
from mcp.types import ElicitResult, Implementation
from .paths import PROJECT_ROOT


load_dotenv(PROJECT_ROOT / ".env")

SERVER_URL = "https://drivemcp.googleapis.com/mcp/v1"
TOKEN_FILE = PROJECT_ROOT / "drive_token.json"
DRIVE_SCOPE = "https://www.googleapis.com/auth/drive"
PROTOCOL_VERSION = "2026-07-28"

_approval_handler = contextvars.ContextVar("drive_approval_handler", default=None)
_active_drive_tool = contextvars.ContextVar(
    "active_drive_tool",
    default="Google Drive action"
)
_pending_approvals = {}
_pending_approvals_lock = threading.Lock()


class PendingDriveApproval:
    def __init__(self, approval_id, conversation_id, display):
        self.approval_id = approval_id
        self.conversation_id = conversation_id
        self.display = display
        self.event = threading.Event()
        self.input_responses = None


def set_drive_approval_handler(handler):
    return _approval_handler.set(handler)


def reset_drive_approval_handler(token):
    _approval_handler.reset(token)


def _build_approval_display(tool_name, input_requests):
    for request_key, request in input_requests.items():
        if not isinstance(request, dict) or request.get("method") != "elicitation/create":
            continue

        params = request.get("params", {})
        if params.get("mode") != "form":
            continue

        properties = params.get("requestedSchema", {}).get("properties", {})
        if len(properties) != 1:
            continue

        field_name, field_schema = next(iter(properties.items()))
        enum_values = field_schema.get("enum", [])
        enum_names = field_schema.get("enumNames", [])
        if not enum_values:
            continue

        return {
            "server": "Google Drive",
            "tool": tool_name,
            "message": params.get(
                "message",
                "Google Drive requests approval for this action."
            ),
            "question": field_schema.get(
                "title",
                "Allow this Google Drive action?"
            ),
            "requestKey": request_key,
            "fieldName": field_name,
            "options": [
                {
                    "value": value,
                    "label": enum_names[index] if index < len(enum_names) else value,
                    "isDeny": str(value).startswith("DENY")
                }
                for index, value in enumerate(enum_values)
            ]
        }

    return None


def request_drive_approval(
    tool_name,
    input_requests,
    request_state,
    conversation_id,
    on_progress,
    cancel_event=None,
    timeout_seconds=300
):
    display = _build_approval_display(tool_name, input_requests)
    if display is None or conversation_id is None or on_progress is None:
        return None

    approval_id = uuid.uuid4().hex
    pending = PendingDriveApproval(approval_id, conversation_id, display)

    with _pending_approvals_lock:
        _pending_approvals[approval_id] = pending

    on_progress({
        "type": "drive_approval_required",
        "title": "Google Drive approval required",
        "detail": display["question"],
        "approval": {"id": approval_id, **display}
    })

    deadline = time.monotonic() + timeout_seconds
    while time.monotonic() < deadline:
        if pending.event.wait(0.25):
            break
        if cancel_event is not None and cancel_event.is_set():
            break

    with _pending_approvals_lock:
        _pending_approvals.pop(approval_id, None)

    if pending.input_responses is not None:
        return pending.input_responses

    return {
        display["requestKey"]: {"action": "cancel"}
    }


def resolve_drive_approval(conversation_id, approval_id, option_value):
    with _pending_approvals_lock:
        pending = _pending_approvals.get(approval_id)
        if pending is None or pending.conversation_id != conversation_id:
            return False

        option = next(
            (
                item for item in pending.display["options"]
                if item["value"] == option_value
            ),
            None
        )
        if option is None:
            return False

        pending.input_responses = {
            pending.display["requestKey"]: {
                "action": "accept",
                "content": {
                    pending.display["fieldName"]: option_value
                }
            }
        }
        pending.event.set()
        return True


def get_pending_drive_approvals(conversation_id):
    with _pending_approvals_lock:
        return [
            {"id": pending.approval_id, **pending.display}
            for pending in _pending_approvals.values()
            if pending.conversation_id == conversation_id
        ]


def get_drive_credentials():
    if not TOKEN_FILE.exists():
        raise RuntimeError(
            "Google Drive is not connected. Run "
            "'python -m automation_agent.drive_auth' to authorize it."
        )

    credentials = Credentials.from_authorized_user_file(str(TOKEN_FILE))

    if not credentials.has_scopes([DRIVE_SCOPE]):
        raise RuntimeError(
            "The saved Google token does not include Drive access. "
            "Run 'python -m automation_agent.drive_auth' again to grant the required scope."
        )

    if credentials.expired and credentials.refresh_token:
        credentials.refresh(Request())
        TOKEN_FILE.write_text(credentials.to_json(), encoding="utf-8")

    if not credentials.valid:
        raise RuntimeError(
            "Google Drive authentication is invalid. Run "
            "'python -m automation_agent.drive_auth' again."
        )

    return credentials


async def _drive_elicitation_callback(context, params):
    if params.mode != "form":
        return ElicitResult(action="cancel")

    input_requests = {
        "approval_choice": {
            "method": "elicitation/create",
            "params": params.model_dump(by_alias=True, exclude_none=True)
        }
    }
    handler = _approval_handler.get()
    if handler is None:
        return ElicitResult(action="cancel")

    input_responses = await asyncio.to_thread(
        handler,
        _active_drive_tool.get(),
        input_requests,
        None,
        {}
    )
    response = input_responses.get("approval_choice", {})
    action = response.get("action", "cancel")
    if action not in {"accept", "decline", "cancel"}:
        return ElicitResult(action="cancel")

    return ElicitResult(
        action=action,
        content=response.get("content")
    )


async def _call_drive_tool(tool_name, arguments):
    credentials = get_drive_credentials()

    async with httpx2.AsyncClient(
        headers={"Authorization": f"Bearer {credentials.token}"},
        timeout=httpx2.Timeout(30.0, read=120.0)
    ) as http_client:
        transport = streamable_http_client(
            SERVER_URL,
            http_client=http_client
        )

        async with Client(
            transport,
            mode=PROTOCOL_VERSION,
            elicitation_callback=_drive_elicitation_callback,
            input_required_max_rounds=3,
            client_info=Implementation(
                name="Personal Automation Agent",
                version="1.0.0"
            )
        ) as client:
            result = await client.call_tool(tool_name, arguments)

            if result.is_error:
                messages = [
                    item.text
                    for item in result.content
                    if hasattr(item, "text")
                ]
                raise RuntimeError(
                    "\n".join(messages) or "Google Drive action failed."
                )

            if result.structured_content is not None:
                return result.structured_content

            return [
                item.text
                for item in result.content
                if hasattr(item, "text")
            ]


def call_drive_tool(tool_name, arguments):
    tool_token = _active_drive_tool.set(tool_name)
    try:
        return {
            "success": True,
            "tool": tool_name,
            "result": asyncio.run(_call_drive_tool(tool_name, arguments))
        }
    except Exception as error:
        return {
            "success": False,
            "tool": tool_name,
            "error": str(error)
        }
    finally:
        _active_drive_tool.reset(tool_token)


def drive_search_files(query, pageSize=20, pageToken=None):
    requested_page_size = max(1, min(int(pageSize), 100))
    current_page_token = pageToken
    files_by_id = {}
    max_pages = 10
    has_more = False

    for _ in range(max_pages):
        arguments = {
            "query": query,
            "pageSize": requested_page_size,
            "excludeContentSnippets": True
        }
        if current_page_token:
            arguments["pageToken"] = current_page_token

        response = call_drive_tool("search_files", arguments)
        if not response.get("success"):
            return response

        payload = response.get("result", {})
        if isinstance(payload, list) and payload:
            payload = payload[0]
        if not isinstance(payload, dict):
            return {
                "success": False,
                "tool": "search_files",
                "error": "Google Drive returned an unexpected search response."
            }

        page_files = payload.get("files", [])
        if not isinstance(page_files, list):
            page_files = []

        for item in page_files:
            if not isinstance(item, dict):
                continue
            file_id = item.get("id")
            if not file_id:
                continue
            files_by_id[file_id] = {
                key: item[key]
                for key in (
                    "id",
                    "title",
                    "mimeType",
                    "fileExtension",
                    "fileSize",
                    "modifiedTime",
                    "parentId",
                    "viewUrl"
                )
                if key in item
            }

        current_page_token = payload.get("nextPageToken")
        if not current_page_token:
            break
    else:
        has_more = bool(current_page_token)

    all_files = list(files_by_id.values())
    max_returned_files = 30
    returned_files = all_files[:max_returned_files]

    return {
        "success": True,
        "tool": "search_files",
        "result": {
            "files": returned_files,
            "totalFound": len(all_files),
            "hasMore": has_more or len(all_files) > max_returned_files,
            "truncated": len(all_files) > max_returned_files,
            "message": (
                f"Found {len(all_files)} file(s)."
                if not has_more
                else f"Found at least {len(all_files)} file(s); additional pages may contain more."
            )
        }
    }


def drive_copy_file(fileId, parentId=None, title=None, pregeneratedId=None):
    arguments = {"fileId": fileId}
    for key, value in {
        "parentId": parentId,
        "title": title,
        "pregeneratedId": pregeneratedId
    }.items():
        if value is not None:
            arguments[key] = value

    return call_drive_tool("copy_file", arguments)


def drive_download_file_content(fileId, exportMimeType=None, revisionId=None):
    arguments = {"fileId": fileId}
    if exportMimeType:
        arguments["exportMimeType"] = exportMimeType
    if revisionId:
        arguments["revisionId"] = revisionId

    return call_drive_tool("download_file_content", arguments)


def drive_get_file_metadata(
    fileId,
    excludeContentSnippets=True,
    includeExternalityState=False,
    includeRichMetadata=False
):
    return call_drive_tool("get_file_metadata", {
        "fileId": fileId,
        "excludeContentSnippets": excludeContentSnippets,
        "includeExternalityState": includeExternalityState,
        "includeRichMetadata": includeRichMetadata
    })


def drive_get_file_permissions(fileId):
    return call_drive_tool("get_file_permissions", {"fileId": fileId})


def drive_get_shared_drive_metadata(sharedDriveId):
    return call_drive_tool(
        "get_shared_drive_metadata",
        {"sharedDriveId": sharedDriveId}
    )


def drive_list_shared_drives(query=None, pageSize=20, pageToken=None):
    arguments = {"pageSize": pageSize}
    if query:
        arguments["query"] = query
    if pageToken:
        arguments["pageToken"] = pageToken

    return call_drive_tool("list_shared_drives", arguments)


def drive_list_file_revisions(fileId):
    return call_drive_tool("list_file_revisions", {"fileId": fileId})


def drive_list_recent_files(orderBy=None, pageSize=20, pageToken=None):
    arguments = {
        "pageSize": pageSize,
        "excludeContentSnippets": True
    }
    if orderBy:
        arguments["orderBy"] = orderBy
    if pageToken:
        arguments["pageToken"] = pageToken

    return call_drive_tool("list_recent_files", arguments)


def drive_trash_file(fileId):
    return call_drive_tool("trash_file", {"fileId": fileId})


def drive_request_access(fileId, role, emailMessage=None):
    if role not in {"reader", "commenter", "writer"}:
        return {
            "success": False,
            "error": "role must be reader, commenter, or writer."
        }

    arguments = {"fileId": fileId, "role": role}
    if emailMessage:
        arguments["emailMessage"] = emailMessage

    return call_drive_tool("request_access", arguments)


def drive_read_file_content(fileId, includeComments=False):
    return call_drive_tool(
        "read_file_content",
        {"fileId": fileId, "includeComments": includeComments}
    )


def drive_create_folder(name, parentId=None):
    return drive_create_file(
        title=name,
        contentMimeType="application/vnd.google-apps.folder",
        parentId=parentId
    )


def drive_create_file(
    title,
    contentMimeType=None,
    parentId=None,
    textContent=None,
    base64Content=None,
    disableConversionToGoogleType=None,
    inheritedPermissionsDisabled=None,
    pregeneratedId=None
):
    if textContent is not None and base64Content is not None:
        return {
            "success": False,
            "error": "Provide textContent or base64Content, not both."
        }

    arguments = {"title": title}
    for key, value in {
        "contentMimeType": contentMimeType,
        "parentId": parentId,
        "textContent": textContent,
        "base64Content": base64Content,
        "disableConversionToGoogleType": disableConversionToGoogleType,
        "inheritedPermissionsDisabled": inheritedPermissionsDisabled,
        "pregeneratedId": pregeneratedId
    }.items():
        if value is not None:
            arguments[key] = value

    if (textContent is not None or base64Content is not None) and not contentMimeType:
        return {
            "success": False,
            "error": "contentMimeType is required when file content is provided."
        }

    return call_drive_tool("create_file", arguments)


def drive_move_file(fileId, parentId):
    return call_drive_tool(
        "update_file",
        {"fileId": fileId, "parentId": parentId}
    )


def drive_move_files(fileIds, parentId):
    if not isinstance(fileIds, list) or not fileIds:
        return {
            "success": False,
            "error": "Provide at least one Google Drive file ID."
        }

    if not isinstance(parentId, str) or not parentId.strip():
        return {
            "success": False,
            "error": "A destination folder ID is required."
        }

    normalized_ids = list(dict.fromkeys(
        file_id.strip()
        for file_id in fileIds
        if isinstance(file_id, str) and file_id.strip()
    ))
    if not normalized_ids:
        return {
            "success": False,
            "error": "No valid Google Drive file IDs were provided."
        }

    if len(normalized_ids) > 100:
        return {
            "success": False,
            "error": "Move at most 100 files per batch."
        }

    moved = []
    failed = []

    for file_id in normalized_ids:
        result = drive_move_file(file_id, parentId.strip())
        if result.get("success"):
            moved.append(file_id)
        else:
            failed.append({
                "fileId": file_id,
                "error": result.get("error", "Google Drive move failed.")
            })

    return {
        "success": not failed,
        "requested": len(normalized_ids),
        "movedCount": len(moved),
        "failedCount": len(failed),
        "movedFileIds": moved,
        "failed": failed,
        "message": (
            f"Moved {len(moved)} of {len(normalized_ids)} files."
            if failed
            else f"Moved all {len(moved)} files successfully."
        )
    }


def drive_upload_file_revision(
    fileId,
    contentMimeType,
    textContent=None,
    base64Content=None,
    etag=None
):
    if (textContent is None) == (base64Content is None):
        return {
            "success": False,
            "error": "Provide exactly one of textContent or base64Content."
        }

    if not contentMimeType:
        return {
            "success": False,
            "error": "contentMimeType is required."
        }

    arguments = {
        "fileId": fileId,
        "contentMimeType": contentMimeType
    }
    if textContent is not None:
        arguments["textContent"] = textContent
    if base64Content is not None:
        arguments["base64Content"] = base64Content
    if etag is not None:
        arguments["etag"] = etag

    return call_drive_tool("upload_file_revision", arguments)