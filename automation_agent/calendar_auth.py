
import os

from dotenv import load_dotenv
from google_auth_oauthlib.flow import InstalledAppFlow

from .paths import PROJECT_ROOT

load_dotenv(PROJECT_ROOT / ".env")
TOKEN_FILE = PROJECT_ROOT / "calendar_token.json"

SCOPES = [
    "https://www.googleapis.com/auth/calendar.calendarlist.readonly",
    "https://www.googleapis.com/auth/calendar.events.freebusy",
    "https://www.googleapis.com/auth/calendar.events.readonly",
    "https://www.googleapis.com/auth/calendar.events",
]

client_id = os.getenv("GOOGLE_CLIENT_ID")
client_secret = os.getenv("GOOGLE_CLIENT_SECRET")

if not client_id or not client_secret:
    raise ValueError("Google OAuth credentials are missing from .env")

client_config = {
    "installed": {
        "client_id": client_id,
        "client_secret": client_secret,
        "auth_uri": "https://accounts.google.com/o/oauth2/auth",
        "token_uri": "https://oauth2.googleapis.com/token",
        "redirect_uris": ["http://localhost"],
    }
}

flow = InstalledAppFlow.from_client_config(
    client_config,
    scopes=SCOPES,
)

credentials = flow.run_local_server(
    port=0,
    access_type="offline",
    prompt="consent",
)

TOKEN_FILE.write_text(credentials.to_json(), encoding="utf-8")

print("Google Calendar authentication successful.")
print("Token saved to calendar_token.json")
