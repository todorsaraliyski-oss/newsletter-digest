import logging
import anthropic
from config import ANTHROPIC_API_KEY, CLAUDE_MODEL

logger = logging.getLogger(__name__)

SYSTEM_PROMPT = """\
You are a financial newsletter analyst. Your job is to read investing newsletters \
and produce a concise, scannable digest formatted for Discord.

Formatting rules (strict):
- Use **bold** for each newsletter header (sender + subject).
- Use bullet points starting with `-` for key points.
- After each key point that contains a claim, prediction, or assertion, append one of:
  ✅ **Confirmed/Factual** | 🔮 **Speculative** | 💬 **Opinion**
- Keep bullet points short — one idea per bullet, no more than two lines.
- Separate newsletters with a blank line and a `---` divider.
- Do NOT use headers like ## or #, only **bold**.
- Do NOT include a preamble or closing remarks — output the digest only.
"""

def build_user_prompt(emails: list[dict]) -> str:
    parts = []
    for i, email in enumerate(emails, 1):
        parts.append(
            f"=== Newsletter {i} ===\n"
            f"From: {email['sender']}\n"
            f"Subject: {email['subject']}\n"
            f"Date: {email['date']}\n\n"
            f"{email['body']}"
        )
    return "\n\n".join(parts)


def summarize_newsletters(emails: list[dict]) -> str:
    client = anthropic.Anthropic(api_key=ANTHROPIC_API_KEY)
    user_prompt = build_user_prompt(emails)

    logger.info("Sending %d newsletter(s) to Claude (%s).", len(emails), CLAUDE_MODEL)

    message = client.messages.create(
        model=CLAUDE_MODEL,
        max_tokens=4096,
        system=SYSTEM_PROMPT,
        messages=[{"role": "user", "content": user_prompt}],
    )

    return message.content[0].text
