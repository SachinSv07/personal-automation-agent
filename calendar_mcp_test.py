
import asyncio
from pathlib import Path

import httpx2
from google.auth.transport.requests import Request
from google.oauth2.credentials import Credentials
from mcp import Client
from mcp.client.streamable_http import streamable_http_client

SERVER_URL = "https://calendarmcp.googleapis.com/mcp/v1"


async def main():
    token_file = Path("calendar_token.json")
    credentials = Credentials.from_authorized_user_file(str(token_file))

    if credentials.expired and credentials.refresh_token:
        credentials.refresh(Request())
        token_file.write_text(credentials.to_json())

    async with httpx2.AsyncClient(
        headers={"Authorization": f"Bearer {credentials.token}"},
        timeout=httpx2.Timeout(30.0, read=300.0),
    ) as http_client:

        transport = streamable_http_client(
            SERVER_URL,
            http_client=http_client,
        )

        async with Client(transport) as client:
            result = await client.call_tool("list_calendars", {})
            print(result)


if __name__ == "__main__":
    asyncio.run(main())
