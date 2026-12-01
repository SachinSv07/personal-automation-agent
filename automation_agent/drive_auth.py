import os

from dotenv import load_dotenv
from google_auth_oauthlib.flow import InstalledAppFlow
from .paths import PROJECT_ROOT


load_dotenv(PROJECT_ROOT / ".env")

DRIVE_SCOPE = "https://www.googleapis.com/auth/drive"
TOKEN_FILE = PROJECT_ROOT / "drive_token.json"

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
        "redirect_uris": ["http://localhost"]
    }
}

flow = InstalledAppFlow.from_client_config(
    client_config,
    scopes=[DRIVE_SCOPE]
)

credentials = flow.run_local_server(
    port=0,
    access_type="offline",
    prompt="consent"
)

TOKEN_FILE.write_text(credentials.to_json(), encoding="utf-8")

print("Google Drive authentication successful.")
print(f"Drive token saved to {TOKEN_FILE.name}")