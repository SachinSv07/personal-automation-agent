import asyncio
import contextvars

import httpx2
from mcp import Client
from mcp.client.streamable_http import streamable_http_client
from mcp.types import ElicitResult, Implementation

from .drive_tools import get_drive_credentials
from .mcp_approvals import McpApprovalRequired, get_mcp_approval_handler


PROTOCOL_VERSION = "2026-07-28"
SERVER_URLS = {
    "docs": "https://docsmcp.googleapis.com/mcp/v1",
    "sheets": "https://sheetsmcp.googleapis.com/mcp/v1",
}
SERVER_NAMES = {
    "docs": "Google Docs",
    "sheets": "Google Sheets",
}
_active_server = contextvars.ContextVar("active_google_workspace_server", default="Google Workspace")


async def _elicitation_callback(context, params):
    if params.mode != "form":
        return ElicitResult(action="cancel")

    handler = get_mcp_approval_handler()
    if handler is None:
        return ElicitResult(action="cancel")

    input_requests = {
        "google_workspace_approval": {
            "method": "elicitation/create",
            "params": params.model_dump(by_alias=True, exclude_none=True),
        }
    }
    input_responses = await asyncio.to_thread(
        handler,
        _active_server.get(),
        input_requests,
        None,
        {},
    )
    response = input_responses.get("google_workspace_approval", {})
    action = response.get("action", "cancel")
    if action not in {"accept", "decline", "cancel"}:
        action = "cancel"

    return ElicitResult(action=action, content=response.get("content"))


async def _call_workspace_tool(service, tool_name, arguments):
    credentials = get_drive_credentials()

    async with httpx2.AsyncClient(
        headers={"Authorization": f"Bearer {credentials.token}"},
        timeout=httpx2.Timeout(30.0, read=120.0),
    ) as http_client:
        transport = streamable_http_client(
            SERVER_URLS[service],
            http_client=http_client,
        )

        async with Client(
            transport,
            mode=PROTOCOL_VERSION,
            elicitation_callback=_elicitation_callback,
            input_required_max_rounds=3,
            client_info=Implementation(
                name="Personal Automation Agent",
                version="1.0.0",
            ),
        ) as client:
            result = await client.call_tool(tool_name, arguments)

            if result.is_error:
                messages = [
                    item.text
                    for item in result.content
                    if hasattr(item, "text")
                ]
                raise RuntimeError(
                    "\n".join(messages) or f"{SERVER_NAMES[service]} action failed."
                )

            if result.structured_content is not None:
                return result.structured_content

            return [
                item.text
                for item in result.content
                if hasattr(item, "text")
            ]


def call_google_workspace_tool(service, tool_name, arguments):
    server_token = _active_server.set(SERVER_NAMES[service])
    try:
        return {
            "success": True,
            "tool": tool_name,
            "result": asyncio.run(
                _call_workspace_tool(service, tool_name, arguments)
            ),
        }
    except McpApprovalRequired:
        raise
    except Exception as error:
        return {
            "success": False,
            "tool": tool_name,
            "error": f"{type(error).__name__}: {error}",
        }
    finally:
        _active_server.reset(server_token)


def docs_read_doc(documentId, commentsIncluded=None):
    arguments = {"documentId": documentId}
    if commentsIncluded is not None:
        arguments["commentsIncluded"] = commentsIncluded
    return call_google_workspace_tool("docs", "read_doc", arguments)


def docs_update_doc(documentId, requests, writeControl=None):
    arguments = {"documentId": documentId, "requests": requests}
    if writeControl is not None:
        arguments["writeControl"] = writeControl
    return call_google_workspace_tool("docs", "update_doc", arguments)


def sheets_get_spreadsheet(
    spreadsheetId,
    includeGridData=None,
    fields=None,
    ranges=None,
    commentsIncluded=None,
):
    arguments = {"spreadsheetId": spreadsheetId}
    for key, value in (
        ("includeGridData", includeGridData),
        ("fields", fields),
        ("ranges", ranges),
        ("commentsIncluded", commentsIncluded),
    ):
        if value is not None:
            arguments[key] = value
    return call_google_workspace_tool("sheets", "get_spreadsheet", arguments)


def sheets_get_values(spreadsheetId, range):
    return call_google_workspace_tool(
        "sheets",
        "get_values",
        {"spreadsheetId": spreadsheetId, "range": range},
    )


def sheets_update_spreadsheet(spreadsheetId, requests, writeControl=None):
    arguments = {"spreadsheetId": spreadsheetId, "requests": requests}
    if writeControl is not None:
        arguments["writeControl"] = writeControl
    return call_google_workspace_tool("sheets", "update_spreadsheet", arguments)


def sheets_update_values(spreadsheetId, range, values):
    return call_google_workspace_tool(
        "sheets",
        "update_values",
        {"spreadsheetId": spreadsheetId, "range": range, "values": values},
    )


def sheets_update_formulas(spreadsheetId, range, formulas):
    return call_google_workspace_tool(
        "sheets",
        "update_formulas",
        {"spreadsheetId": spreadsheetId, "range": range, "formulas": formulas},
    )


def sheets_insert_dimension(
    spreadsheetId,
    sheetId,
    dimension,
    startIndex,
    endIndex,
    inheritFromBefore=None,
):
    arguments = {
        "spreadsheetId": spreadsheetId,
        "sheetId": sheetId,
        "dimension": dimension,
        "startIndex": startIndex,
        "endIndex": endIndex,
    }
    if inheritFromBefore is not None:
        arguments["inheritFromBefore"] = inheritFromBefore
    return call_google_workspace_tool("sheets", "insert_dimension", arguments)


def sheets_copy_sheet_to_another_spreadsheet(
    spreadsheetId,
    sheetId,
    destinationSpreadsheetId,
):
    return call_google_workspace_tool(
        "sheets",
        "copy_sheet_to_another_spreadsheet",
        {
            "spreadsheetId": spreadsheetId,
            "sheetId": sheetId,
            "destinationSpreadsheetId": destinationSpreadsheetId,
        },
    )


def sheets_batch_clear_values(spreadsheetId, ranges):
    return call_google_workspace_tool(
        "sheets",
        "batch_clear_values",
        {"spreadsheetId": spreadsheetId, "ranges": ranges},
    )


def sheets_append_values(spreadsheetId, range, values):
    return call_google_workspace_tool(
        "sheets",
        "append_values",
        {"spreadsheetId": spreadsheetId, "range": range, "values": values},
    )