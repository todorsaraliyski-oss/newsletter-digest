import json
import os
import base64
import logging
from datetime import datetime, timedelta, timezone
from email import message_from_bytes
from html.parser import HTMLParser

from google.oauth2.credentials import Credentials
from google.auth.transport.requests import Request
from google_auth_oauthlib.flow import InstalledAppFlow
from googleapiclient.discovery import build

from config import (
    GMAIL_LABEL,
    DIGEST_HOURS_LOOKBACK,
    GMAIL_CREDENTIALS_JSON,
    GMAIL_CREDENTIALS_JSON_CONTENT,
    GMAIL_TOKEN_JSON,
    GMAIL_TOKEN_JSON_CONTENT,
)

logger = logging.getLogger(__name__)

SCOPES = ["https://www.googleapis.com/auth/gmail.readonly"]


class _HTMLStripper(HTMLParser):
    def __init__(self):
        super().__init__()
        self._lines = []
        self._skip = False

    def handle_starttag(self, tag, attrs):
        if tag in ("script", "style"):
            self._skip = True
        if tag in ("br", "p", "div", "li", "tr"):
            self._lines.append("\n")

    def handle_endtag(self, tag):
        if tag in ("script", "style"):
            self._skip = False

    def handle_data(self, data):
        if not self._skip:
            self._lines.append(data)

    def get_text(self):
        raw = "".join(self._lines)
        # Collapse excessive blank lines
        lines = [l.rstrip() for l in raw.splitlines()]
        collapsed = []
        blank_count = 0
        for line in lines:
            if line == "":
                blank_count += 1
                if blank_count <= 1:
                    collapsed.append(line)
            else:
                blank_count = 0
                collapsed.append(line)
        return "\n".join(collapsed).strip()


def _strip_html(html: str) -> str:
    stripper = _HTMLStripper()
    stripper.feed(html)
    return stripper.get_text()


def _load_credentials_from_env() -> dict | None:
    if GMAIL_CREDENTIALS_JSON_CONTENT:
        return json.loads(GMAIL_CREDENTIALS_JSON_CONTENT)
    if os.path.exists(GMAIL_CREDENTIALS_JSON):
        with open(GMAIL_CREDENTIALS_JSON) as f:
            return json.load(f)
    return None


def _load_token_from_env() -> dict | None:
    if GMAIL_TOKEN_JSON_CONTENT:
        return json.loads(GMAIL_TOKEN_JSON_CONTENT)
    if os.path.exists(GMAIL_TOKEN_JSON):
        with open(GMAIL_TOKEN_JSON) as f:
            return json.load(f)
    return None


def _save_token(creds: Credentials) -> None:
    # Only write to disk if a file path is configured (not inline mode)
    if not GMAIL_TOKEN_JSON_CONTENT and GMAIL_TOKEN_JSON:
        with open(GMAIL_TOKEN_JSON, "w") as f:
            f.write(creds.to_json())


def get_gmail_service():
    creds = None

    token_data = _load_token_from_env()
    if token_data:
        creds = Credentials.from_authorized_user_info(token_data, SCOPES)

    if creds and creds.expired and creds.refresh_token:
        creds.refresh(Request())
        _save_token(creds)

    if not creds or not creds.valid:
        cred_data = _load_credentials_from_env()
        if cred_data is None:
            raise RuntimeError(
                "Gmail credentials not found. Set GMAIL_CREDENTIALS_JSON or "
                "GMAIL_CREDENTIALS_JSON_CONTENT in your environment."
            )
        # Write to a temp file so InstalledAppFlow can read it
        tmp_path = "/tmp/_gmail_credentials.json"
        with open(tmp_path, "w") as f:
            json.dump(cred_data, f)
        flow = InstalledAppFlow.from_client_secrets_file(tmp_path, SCOPES)
        creds = flow.run_local_server(port=0)
        _save_token(creds)

    return build("gmail", "v1", credentials=creds)


def _extract_body(msg) -> str:
    """Walk a Message object and return the best plain-text body."""
    plain_parts = []
    html_parts = []

    if msg.is_multipart():
        for part in msg.walk():
            ct = part.get_content_type()
            cd = str(part.get("Content-Disposition", ""))
            if "attachment" in cd:
                continue
            if ct == "text/plain":
                plain_parts.append(part.get_payload(decode=True).decode("utf-8", errors="replace"))
            elif ct == "text/html":
                html_parts.append(part.get_payload(decode=True).decode("utf-8", errors="replace"))
    else:
        payload = msg.get_payload(decode=True)
        if payload:
            text = payload.decode("utf-8", errors="replace")
            if msg.get_content_type() == "text/html":
                html_parts.append(text)
            else:
                plain_parts.append(text)

    if plain_parts:
        return "\n".join(plain_parts).strip()
    if html_parts:
        return _strip_html("\n".join(html_parts))
    return "(no body)"


def fetch_newsletters() -> list[dict]:
    """Return a list of email dicts from the configured Gmail label in the last N hours."""
    service = get_gmail_service()

    cutoff = datetime.now(timezone.utc) - timedelta(hours=DIGEST_HOURS_LOOKBACK)
    # Gmail search uses Unix epoch seconds
    after_ts = int(cutoff.timestamp())
    query = f"label:{GMAIL_LABEL} after:{after_ts}"

    logger.info("Gmail query: %s", query)

    result = service.users().messages().list(userId="me", q=query, maxResults=50).execute()
    message_stubs = result.get("messages", [])

    if not message_stubs:
        logger.info("No messages matched.")
        return []

    emails = []
    for stub in message_stubs:
        raw = (
            service.users()
            .messages()
            .get(userId="me", id=stub["id"], format="raw")
            .execute()
        )
        raw_bytes = base64.urlsafe_b64decode(raw["raw"])
        msg = message_from_bytes(raw_bytes)

        sender = msg.get("From", "Unknown Sender")
        subject = msg.get("Subject", "(no subject)")
        date_str = msg.get("Date", "")
        body = _extract_body(msg)

        emails.append(
            {
                "sender": sender,
                "subject": subject,
                "date": date_str,
                "body": body[:8000],  # cap per email to keep Claude prompt manageable
            }
        )
        logger.info("Fetched: %s — %s", sender, subject)

    return emails
