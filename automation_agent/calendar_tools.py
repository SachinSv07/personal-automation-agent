
import asyncio
import traceback

import httpx2
from google.auth.transport.requests import Request
from google.oauth2.credentials import Credentials

from mcp import Client
from mcp.types import ElicitRequestParams, ElicitResult
from mcp.client import ClientRequestContext
from mcp.client.streamable_http import streamable_http_client
from .paths import PROJECT_ROOT


SERVER_URL = "https://calendarmcp.googleapis.com/mcp/v1"
TOKEN_FILE = PROJECT_ROOT / "calendar_token.json"

DEFAULT_TIMEZONE = "Asia/Kolkata"


async def handle_elicitation(
    context: ClientRequestContext,
    params: ElicitRequestParams
) -> ElicitResult:

    print("\n========== CALENDAR CONFIRMATION ==========")
    print("Google Calendar requests your approval.")
    print(f"Action: {params.message}")

    if params.mode != "form":
        print("Unsupported confirmation mode.")
        return ElicitResult(action="decline")

    schema = params.requested_schema
    properties = schema.get("properties", {})
    content = {}

    for name, definition in properties.items():

        field_type = definition.get("type")

        if "enum" in definition:
            choices = definition["enum"]

            print("\nAvailable choices:")
            for index, choice in enumerate(choices, start=1):
                label = definition.get("enumNames", [])
                display = label[index - 1] if index <= len(label) else choice
                print(f"{index}. {display}")

            answer = await asyncio.to_thread(
                input,
                "Choose an option (1 to allow, 2 to deny): "
            )

            if answer.strip() == "1" and "ALLOW_ONCE" in choices:
                content[name] = "ALLOW_ONCE"
            else:
                print("Action declined.")
                return ElicitResult(action="decline")

        elif field_type == "boolean":
            answer = await asyncio.to_thread(
                input,
                "Approve this action? Type YES or NO: "
            )

            if answer.strip().upper() != "YES":
                return ElicitResult(action="decline")

            content[name] = True

        elif field_type == "string":
            content[name] = await asyncio.to_thread(
                input,
                f"Enter {name}: "
            )

        else:
            print(f"Unsupported confirmation field: {name}")
            return ElicitResult(action="decline")

    print("Confirmation accepted.")
    print("===========================================\n")

    return ElicitResult(action="accept", content=content)


async def _call_mcp_tool(tool_name, arguments=None):

    credentials = Credentials.from_authorized_user_file(
        str(TOKEN_FILE)
    )

    if credentials.expired and credentials.refresh_token:
        credentials.refresh(Request())
        TOKEN_FILE.write_text(
            credentials.to_json(),
            encoding="utf-8"
        )

    if not credentials.valid:
        raise RuntimeError(
            "Google Calendar authentication is invalid. "
            "Run 'python -m automation_agent.calendar_auth' again."
        )

    async with httpx2.AsyncClient(
        headers={
            "Authorization": f"Bearer {credentials.token}"
        },
        timeout=httpx2.Timeout(30.0, read=300.0)
    ) as http_client:

        transport = streamable_http_client(
            SERVER_URL,
            http_client=http_client
        )

        async with Client(
            transport,
            mode="2026-07-28",
            elicitation_callback=handle_elicitation
        ) as client:

            result = await client.call_tool(
                tool_name,
                arguments or {}
            )

            if result.is_error:
                raise RuntimeError(
                    f"Calendar operation failed: {result.content}"
                )

            if result.structured_content is not None:
                return result.structured_content

            return [
                item.text
                for item in result.content
                if hasattr(item, "text")
            ]


def call_calendar_tool(tool_name, arguments=None):

    try:
        return asyncio.run(
            _call_mcp_tool(tool_name, arguments)
        )

    except Exception as error:
        print("\n========== CALENDAR MCP ERROR ==========")
        print(f"Tool: {tool_name}")
        print(f"Arguments: {arguments}")
        traceback.print_exception(error)
        print("========================================\n")

        return {
            "success": False,
            "error": repr(error)
        }


def calendar_list_calendars():
    return call_calendar_tool("list_calendars")


def calendar_list_events(**kwargs):

    if not kwargs.get("timeZone"):
        kwargs["timeZone"] = DEFAULT_TIMEZONE

    return call_calendar_tool("list_events", kwargs)


def calendar_search_events(query, **kwargs):

    if not kwargs.get("timeZone"):
        kwargs["timeZone"] = DEFAULT_TIMEZONE

    return call_calendar_tool(
        "search_events",
        {"query": query, **kwargs}
    )


def calendar_get_event(eventId, **kwargs):
    return call_calendar_tool(
        "get_event",
        {"eventId": eventId, **kwargs}
    )


def calendar_create_event(summary, startTime, endTime, **kwargs):

    if not kwargs.get("timeZone"):
        kwargs["timeZone"] = DEFAULT_TIMEZONE

    return call_calendar_tool(
        "create_event",
        {
            "summary": summary,
            "startTime": startTime,
            "endTime": endTime,
            **kwargs
        }
    )


def calendar_update_event(eventId, **kwargs):

    if not kwargs.get("timeZone"):
        kwargs["timeZone"] = DEFAULT_TIMEZONE

    return call_calendar_tool(
        "update_event",
        {"eventId": eventId, **kwargs}
    )


def calendar_delete_event(eventId, **kwargs):
    return call_calendar_tool(
        "delete_event",
        {"eventId": eventId, **kwargs}
    )


def calendar_suggest_time(attendeeEmails, startTime, endTime, **kwargs):

    if not kwargs.get("timeZone"):
        kwargs["timeZone"] = DEFAULT_TIMEZONE

    return call_calendar_tool(
        "suggest_time",
        {
            "attendeeEmails": attendeeEmails,
            "startTime": startTime,
            "endTime": endTime,
            **kwargs
        }
    )


def calendar_respond_to_event(eventId, responseStatus, **kwargs):
    return call_calendar_tool(
        "respond_to_event",
        {
            "eventId": eventId,
            "responseStatus": responseStatus,
            **kwargs
        }
    )
