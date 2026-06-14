import logging
import requests
from config import DISCORD_WEBHOOK_URL, DISCORD_MAX_CHARS

logger = logging.getLogger(__name__)


def _split_message(text: str, limit: int = DISCORD_MAX_CHARS) -> list[str]:
    """Split text into chunks that fit Discord's per-message character limit.

    Splits on newlines where possible to avoid cutting mid-sentence.
    """
    if len(text) <= limit:
        return [text]

    chunks = []
    current = []
    current_len = 0

    for line in text.splitlines(keepends=True):
        if current_len + len(line) > limit:
            if current:
                chunks.append("".join(current))
            current = []
            current_len = 0
            # If a single line itself exceeds the limit, hard-split it
            while len(line) > limit:
                chunks.append(line[:limit])
                line = line[limit:]
        current.append(line)
        current_len += len(line)

    if current:
        chunks.append("".join(current))

    return chunks


def post_to_discord(content: str) -> None:
    if not DISCORD_WEBHOOK_URL:
        raise ValueError("DISCORD_WEBHOOK_URL is not set.")

    chunks = _split_message(content)
    logger.info("Posting digest in %d message(s) to Discord.", len(chunks))

    for i, chunk in enumerate(chunks, 1):
        resp = requests.post(
            DISCORD_WEBHOOK_URL,
            json={"content": chunk},
            timeout=10,
        )
        resp.raise_for_status()
        logger.info("Posted chunk %d/%d (status %s).", i, len(chunks), resp.status_code)


def post_error_to_discord(error_message: str) -> None:
    """Best-effort error notification — swallows secondary failures."""
    if not DISCORD_WEBHOOK_URL:
        return
    try:
        requests.post(
            DISCORD_WEBHOOK_URL,
            json={"content": f"⚠️ **Newsletter digest failed:**\n```\n{error_message[:1800]}\n```"},
            timeout=10,
        )
    except Exception:
        logger.exception("Failed to post error notification to Discord.")
