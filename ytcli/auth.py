"""OAuth 2.0 handling for the YouTube Data + Analytics APIs.

Uses the installed-app flow: the first run opens a browser to authorize, then
caches a refreshable token so later runs are non-interactive.
"""

import os
from pathlib import Path

from google.auth.transport.requests import Request
from google.oauth2.credentials import Credentials
from google_auth_oauthlib.flow import InstalledAppFlow
from googleapiclient.discovery import build

# youtube.upload  -> upload videos
# youtube         -> set thumbnails, read channel/video metadata
# yt-analytics    -> read analytics reports
SCOPES = [
    "https://www.googleapis.com/auth/youtube.upload",
    "https://www.googleapis.com/auth/youtube",
    "https://www.googleapis.com/auth/yt-analytics.readonly",
]

CONFIG_DIR = Path(
    os.environ.get("YTCLI_CONFIG_DIR", Path.home() / ".config" / "ytcli")
)
DEFAULT_CLIENT_SECRET = CONFIG_DIR / "client_secret.json"
DEFAULT_TOKEN = CONFIG_DIR / "token.json"

_cached_creds = None


def get_credentials(client_secret=None, token_path=None):
    """Return valid OAuth credentials, running the browser flow if needed."""
    global _cached_creds
    if _cached_creds is not None and _cached_creds.valid:
        return _cached_creds

    client_secret = Path(
        client_secret
        or os.environ.get("YTCLI_CLIENT_SECRET", DEFAULT_CLIENT_SECRET)
    )
    token_path = Path(
        token_path or os.environ.get("YTCLI_TOKEN", DEFAULT_TOKEN)
    )

    creds = None
    if token_path.exists():
        creds = Credentials.from_authorized_user_file(str(token_path), SCOPES)

    if not creds or not creds.valid:
        if creds and creds.expired and creds.refresh_token:
            creds.refresh(Request())
        else:
            if not client_secret.exists():
                raise FileNotFoundError(
                    f"OAuth client secret not found at {client_secret}.\n"
                    "Download an OAuth 'Desktop app' client from the Google "
                    "Cloud Console and save it there, or set the "
                    "YTCLI_CLIENT_SECRET environment variable. See the README."
                )
            flow = InstalledAppFlow.from_client_secrets_file(
                str(client_secret), SCOPES
            )
            creds = flow.run_local_server(port=0)
        token_path.parent.mkdir(parents=True, exist_ok=True)
        token_path.write_text(creds.to_json())
        token_path.chmod(0o600)  # refresh token is a long-lived credential

    _cached_creds = creds
    return creds


def youtube_client(**kw):
    """Build a YouTube Data API v3 client."""
    return build("youtube", "v3", credentials=get_credentials(**kw))


def analytics_client(**kw):
    """Build a YouTube Analytics API v2 client."""
    return build("youtubeAnalytics", "v2", credentials=get_credentials(**kw))
