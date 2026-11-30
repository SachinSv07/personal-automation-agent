
import asyncio
from pathlib import Path

import httpx2
from google.auth.transport.requests import Request
from google.oauth2.credentials import Credentials

from mcp import Client
from mcp.types import ElicitResult
from mcp.client.streamable_http import streamable_http_client


SERVER_URL = "https://calendarmcp.googleapis.com/mcp/v1"
TOKEN_FILE = Path("calendar_token.json")

TEST_EVENT_ID = "ibcmlkvlgbmfmh9bfv4vl8bn3o"


async def handle_elicitation(context, params):
    print("\n========== ELICITATION CALLBACK ==========")
    print("Message:", params.message)
    print("Mode:", params.mode)

    if params.mode == "form":
        print("Requested schema:", params.requested_schema)

    print("Automatically declining for safety.")
    print("==========================================\n")

    return ElicitResult(action="decline")


async def main():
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
        raise RuntimeError("Google authentication is invalid.")

    async with httpx2.AsyncClient(
        headers={
            "Authorization": f"Bearer {credentials.token}"
        },
        timeout=30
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

            print("Connected:", client.protocol_version)
            print("Testing deletion confirmation (will decline)...")

            result = await client.call_tool(
                "delete_event",
                {"eventId": TEST_EVENT_ID}
            )

            print("\nTool result:")
            print("Is error:", result.is_error)
            print("Content:", result.content)
            print("Structured content:", result.structured_content)


if __name__ == "__main__":
    asyncio.run(main())
