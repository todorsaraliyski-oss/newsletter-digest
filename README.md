# Daily Investing Newsletter Digest Bot

Fetches emails from a Gmail label, summarizes them with Claude, and posts a Discord digest every morning.

---

## Architecture

```
Gmail (label: Investing-Newsletters)
        ↓  Gmail API (OAuth)
  gmail_fetcher.py
        ↓  list of {sender, subject, date, body}
claude_summarizer.py  ←→  Anthropic API (claude-sonnet-4-6)
        ↓  formatted Discord markdown
 discord_poster.py
        ↓  HTTP webhook
    Discord channel
```

Scheduled via **GitHub Actions** (recommended) — no server required, runs for free within GitHub's free-tier minutes.

---

## Setup

### 1. Gmail OAuth credentials

1. Go to [Google Cloud Console](https://console.cloud.google.com/) → create a project (or use an existing one).
2. Enable the **Gmail API**: APIs & Services → Library → search "Gmail API" → Enable.
3. Create OAuth credentials: APIs & Services → Credentials → **Create Credentials** → **OAuth client ID**.
   - Application type: **Desktop app**.
   - Download the JSON file — this is your `credentials.json`.
4. Add your Gmail account as a **Test user** (OAuth consent screen → Test users) while the app is in testing mode.

**Generate the token (one-time, on your local machine):**

```bash
pip install -r requirements.txt
cp .env.example .env
# edit .env: set GMAIL_CREDENTIALS_JSON=path/to/credentials.json
python - <<'EOF'
from gmail_fetcher import get_gmail_service
get_gmail_service()   # opens browser for OAuth consent
EOF
```

This writes `token.json`. You only need to do this once — the token auto-refreshes.

**For GitHub Actions**, store both files as secrets (see step 4).

---

### 2. Anthropic API key

1. Sign up at [console.anthropic.com](https://console.anthropic.com/).
2. Go to **API Keys** → **Create Key**.
3. Copy the key (`sk-ant-...`).

---

### 3. Discord webhook

1. Open your Discord server → channel settings → **Integrations** → **Webhooks** → **New Webhook**.
2. Name it, choose the channel, click **Copy Webhook URL**.

---

### 4. Gmail label

Create a Gmail label named `Investing-Newsletters` (or whatever you set `GMAIL_LABEL` to).
Set up a Gmail filter to automatically apply that label to newsletters as they arrive:
- Settings → Filters and Blocked Addresses → Create a new filter.
- Match by sender domain, e.g. `from:(*@morningbrew.com OR *@substack.com)`.
- Action: **Apply the label: Investing-Newsletters**.

---

### 5. Local testing

```bash
cp .env.example .env
# Fill in all values in .env
pip install -r requirements.txt
python main.py
```

---

### 6. Deploy to GitHub Actions (recommended)

**Why GitHub Actions over a local cron job?**
- Runs even if your laptop is off or sleeping.
- Free for public repos; generous free minutes for private repos (~2000 min/month).
- Logs every run with timestamps.
- Tradeoff: slight cold-start latency (~30s) and the scheduler can drift by a few minutes — fine for a daily digest.

**Steps:**

1. Push this repo to GitHub.
2. Go to your repo → **Settings** → **Secrets and variables** → **Actions**.
3. Add the following **Secrets**:

| Secret name | Value |
|---|---|
| `ANTHROPIC_API_KEY` | Your Anthropic key |
| `DISCORD_WEBHOOK_URL` | Your Discord webhook URL |
| `GMAIL_CREDENTIALS_JSON_CONTENT` | Contents of `credentials.json` (paste the raw JSON) |
| `GMAIL_TOKEN_JSON_CONTENT` | Contents of `token.json` (paste the raw JSON) |

4. Optionally add **Variables** (not secrets — these are non-sensitive):

| Variable | Default | Notes |
|---|---|---|
| `GMAIL_LABEL` | `Investing-Newsletters` | The Gmail label to query |
| `DIGEST_HOURS_LOOKBACK` | `24` | How many hours back to look |

5. The workflow runs at **08:00 UTC** daily. To change the time, edit `cron: "0 8 * * *"` in [`.github/workflows/daily-digest.yml`](.github/workflows/daily-digest.yml). Use [crontab.guru](https://crontab.guru) to generate the right expression.

6. To run immediately: Actions tab → **Daily Investing Newsletter Digest** → **Run workflow**.

---

### 7. Token refresh & re-authorization

The OAuth token auto-refreshes silently as long as `GMAIL_TOKEN_JSON_CONTENT` is kept up to date. For GitHub Actions, the token refresh happens in-memory during each run (the secret itself isn't updated automatically). If the refresh token expires (after ~6 months of no use, or if you revoke access), you'll need to re-run the local authorization step and update the secret.

---

## Configuration reference

All config lives in [`.env`](.env.example) / environment variables:

| Variable | Required | Default | Description |
|---|---|---|---|
| `ANTHROPIC_API_KEY` | ✅ | — | Anthropic API key |
| `DISCORD_WEBHOOK_URL` | ✅ | — | Discord channel webhook |
| `GMAIL_CREDENTIALS_JSON_CONTENT` | ✅* | — | OAuth client JSON (inline) |
| `GMAIL_TOKEN_JSON_CONTENT` | ✅* | — | OAuth token JSON (inline) |
| `GMAIL_CREDENTIALS_JSON` | ✅* | `credentials.json` | Path to OAuth client JSON |
| `GMAIL_TOKEN_JSON` | ✅* | `token.json` | Path to OAuth token JSON |
| `GMAIL_LABEL` | | `Investing-Newsletters` | Gmail label to query |
| `DIGEST_HOURS_LOOKBACK` | | `24` | Hours back to look for emails |

*Either the `_CONTENT` (inline JSON string) or path variant is required for credentials and token.

---

## File structure

```
newsletter-digest/
├── main.py                  # entrypoint
├── gmail_fetcher.py         # Gmail API + HTML stripping
├── claude_summarizer.py     # Anthropic API call
├── discord_poster.py        # Discord webhook + message splitting
├── config.py                # all config/env vars in one place
├── requirements.txt
├── .env.example
└── .github/
    └── workflows/
        └── daily-digest.yml # GitHub Actions schedule
```
