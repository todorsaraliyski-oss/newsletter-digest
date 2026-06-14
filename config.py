import os
from dotenv import load_dotenv

load_dotenv()

# Gmail settings
GMAIL_LABEL = os.getenv("GMAIL_LABEL", "Investing-Newsletters")
DIGEST_HOURS_LOOKBACK = int(os.getenv("DIGEST_HOURS_LOOKBACK", "24"))

# OAuth credential sources — file path takes priority; fallback to inline JSON string
GMAIL_CREDENTIALS_JSON = os.getenv("GMAIL_CREDENTIALS_JSON", "credentials.json")
GMAIL_CREDENTIALS_JSON_CONTENT = os.getenv("GMAIL_CREDENTIALS_JSON_CONTENT")
GMAIL_TOKEN_JSON = os.getenv("GMAIL_TOKEN_JSON", "token.json")
GMAIL_TOKEN_JSON_CONTENT = os.getenv("GMAIL_TOKEN_JSON_CONTENT")

# Anthropic
ANTHROPIC_API_KEY = os.getenv("ANTHROPIC_API_KEY")
CLAUDE_MODEL = "claude-sonnet-4-6"

# Discord
DISCORD_WEBHOOK_URL = os.getenv("DISCORD_WEBHOOK_URL")

# Discord message character limit
DISCORD_MAX_CHARS = 2000
