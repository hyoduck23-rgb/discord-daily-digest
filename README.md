<<<<<<< HEAD
# discord-daily-digest

[![CI](https://github.com/hyoduck23-rgb/discord-daily-digest/actions/workflows/ci.yml/badge.svg)](https://github.com/hyoduck23-rgb/discord-daily-digest/actions/workflows/ci.yml)
[![Python 3.11+](https://img.shields.io/badge/python-3.11+-blue.svg)](https://www.python.org/downloads/)
[![License: MIT](https://img.shields.io/badge/License-MIT-green.svg)](LICENSE)

A lightweight, self-hosted Discord bot that automatically collects messages from selected channels and posts a structured daily digest for community managers and moderators.

## Why `discord-daily-digest`?

Busy Discord servers generate hundreds of messages across help channels, bug reports, and feedback threads every day. Moderators often miss recurring issues or important user sentiment without scrolling through hours of chat logs. `discord-daily-digest` solves this by summarizing daily activity into a single, scannable digest—delivered on a schedule or on demand—without relying on closed-source SaaS bots.

## Features

- **Scheduled Daily Digests:** Automatically summarizes the last 24 hours of activity across configured channels at your chosen UTC time.
- **Flexible Summarization:** Supports any OpenAI-compatible LLM API (`LLM_API_KEY`) and includes a **zero-API extractive fallback** out of the box.
- **On-Demand Slash Commands:** Run `/digest-now` anytime to generate an instant summary (1–168 hours), or `/digest-status` to inspect your configuration.
- **Anonymous Letter / Feedback:** Built-in `cogs/anonymous.py` module lets members send anonymous DM letters with one-time replies via `/편지함설치`.
- **Self-Hosted & Privacy-First:** Runs entirely on your own infrastructure (`python bot.py` or Docker) with your own API key.
- **Minimal Footprint:** Pure Python (`discord.py`, `httpx`, `python-dotenv`) with simple `.env` configuration.

## Preview

> *Add 1–2 screenshots of the generated Discord embed here (e.g., `docs/digest-preview.png`).*

## Quick Start

### 1. Clone the repository

```bash
git clone https://github.com/hyoduck23-rgb/discord-daily-digest.git
cd discord-daily-digest
```

### 2. Install dependencies

```bash
python -m venv .venv
# Windows (cmd)
.venv\Scripts\activate.bat
# Windows (PowerShell)
.venv\Scripts\Activate.ps1
# macOS / Linux
source .venv/bin/activate

pip install -r requirements.txt
```

### 3. Configure environment variables

Copy `.env.example` to `.env` and fill in your credentials:

```bash
cp .env.example .env
```

| Variable | Required | Description |
| --- | --- | --- |
| `DISCORD_TOKEN` | Yes | Discord Bot Token from the Developer Portal |
| `ADMIN_CHANNEL_ID` | Yes | Target channel ID where the daily digest is posted |
| `SOURCE_CHANNEL_IDS` | No | Comma-separated channel IDs to monitor (leave empty to scan all readable text channels) |
| `DIGEST_HOUR_UTC` | No | Scheduled UTC hour to post the digest (default: `9`) |
| `DIGEST_MINUTE_UTC` | No | Scheduled UTC minute to post the digest (default: `0`) |
| `GUILD_ID` | No | Guild ID for instant slash command syncing during testing |
| `LLM_API_KEY` | No | OpenAI-compatible API key (uses extractive fallback if empty) |
| `LLM_BASE_URL` | No | OpenAI-compatible base URL (default: `https://api.openai.com/v1`) |
| `LLM_MODEL` | No | Model name for LLM summaries (default: `gpt-4o-mini`) |

### 4. Run the bot

```bash
python bot.py
```

Or deploy with Docker:

```bash
docker build -t discord-daily-digest .
docker run -d --name daily-digest-bot --env-file .env --restart unless-stopped discord-daily-digest
```

## Required Discord Bot Permissions

Enable **Message Content Intent** and **Server Members Intent** in the Discord Developer Portal (**Bot → Privileged Gateway Intents**), and invite the bot with:

- `View Channels`
- `Read Message History`
- `Send Messages`
- `Embed Links`

## Commands

| Command | Access | Description |
| --- | --- | --- |
| `/digest-now [hours]` | Administrator | Immediately generates and posts a digest for the last `hours` (default: 24) |
| `/digest-status` | Administrator | Displays the current schedule, channels, and summarizer mode |
| `/편지함설치 <channel>` | Administrator | Posts and pins the anonymous letter box panel in the target channel |

## Roadmap

- [ ] Multi-language digest output support
- [ ] `docker-compose.yml` deployment support
- [ ] Configurable prompt templates per channel category
- [ ] Weekly trend & sentiment comparison report

## Contributing

Contributions, bug reports, and feature suggestions are welcome! Please open an issue first to discuss major changes.

1. Fork the repository
2. Create a feature branch (`git checkout -b feat/your-feature`)
3. Commit your changes (`git commit -m "feat: add your feature"`)
4. Push to the branch (`git push origin feat/your-feature`)
5. Open a Pull Request

## License

This project is licensed under the [MIT License](LICENSE).
=======
디스코드에서 같은 서버의 멤버에게 익명의 DM을 보내는 디스코드 봇
/install 로 설치
>>>>>>> old-bot/main
