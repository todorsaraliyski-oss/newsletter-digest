#!/usr/bin/env python3
"""
Daily Investing Newsletter Digest
Fetches newsletters from Gmail, summarizes via Claude, posts to Discord.
"""

import logging
import sys

from gmail_fetcher import fetch_newsletters
from claude_summarizer import summarize_newsletters
from discord_poster import post_to_discord, post_error_to_discord
from config import GMAIL_LABEL, DIGEST_HOURS_LOOKBACK

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
    handlers=[logging.StreamHandler(sys.stdout)],
)
logger = logging.getLogger(__name__)


def run_digest() -> None:
    logger.info(
        "Starting digest: label=%r, lookback=%dh", GMAIL_LABEL, DIGEST_HOURS_LOOKBACK
    )

    try:
        emails = fetch_newsletters()
    except Exception as exc:
        msg = f"Gmail fetch failed: {exc}"
        logger.exception(msg)
        post_error_to_discord(msg)
        sys.exit(1)

    if not emails:
        logger.info("No newsletters found — posting notice to Discord.")
        post_to_discord(
            f"📭 No newsletters found in **{GMAIL_LABEL}** in the last "
            f"{DIGEST_HOURS_LOOKBACK} hours."
        )
        return

    try:
        digest = summarize_newsletters(emails)
    except Exception as exc:
        msg = f"Claude summarization failed: {exc}"
        logger.exception(msg)
        post_error_to_discord(msg)
        sys.exit(1)

    header = (
        f"📰 **Daily Investing Digest** — {len(emails)} newsletter(s) "
        f"from the last {DIGEST_HOURS_LOOKBACK}h\n\n"
    )
    full_message = header + digest

    try:
        post_to_discord(full_message)
    except Exception as exc:
        msg = f"Discord post failed: {exc}"
        logger.exception(msg)
        # Don't recurse into post_error_to_discord if Discord itself is down
        sys.exit(1)

    logger.info("Digest complete.")


if __name__ == "__main__":
    run_digest()
