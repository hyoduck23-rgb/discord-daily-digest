# discord-daily-digest

[![CI](https://github.com/hyoduck23-rgb/discord-daily-digest/actions/workflows/ci.yml/badge.svg)](https://github.com/hyoduck23-rgb/discord-daily-digest/actions/workflows/ci.yml)
[![Python 3.11+](https://img.shields.io/badge/python-3.11+-blue.svg)](https://www.python.org/downloads/)
[![discord.py 2.4+](https://img.shields.io/badge/discord.py-2.4%2B-5865F2.svg)](https://discordpy.readthedocs.io/)
[![License: MIT](https://img.shields.io/badge/License-MIT-green.svg)](LICENSE)

A lightweight, self-hosted Discord community operations bot built with a modular **Cog architecture**. It combines automated **daily channel discussion digests** (with optional OpenAI-compatible LLM summarization and a zero-API extractive fallback) with an **anonymous DM letter / feedback module**.

---

## Why `discord-daily-digest`?

Active Discord communities generate hundreds of messages every day across support, feedback, and discussion channels. Moderators often miss recurring issues or important user sentiment without manually scrolling through hours of chat history—while members sometimes hesitate to share candid feedback publicly.

`discord-daily-digest` addresses both problems in a single, minimal, self-hosted Python bot:
- **Daily Moderation Digests (`cogs/digest.py`):** Collects recent channel activity on a UTC schedule or on demand and delivers a concise summary embed to your admin channel.
- **Anonymous Community Letters (`cogs/anonymous.py`):** Lets members send private, anonymous DM letters with one-time replies using persistent Discord UI views and modals.
- **Zero Lock-In & Privacy-First:** Runs entirely on your own server or container (`Dockerfile` included), works out of the box without paid API keys via extractive fallback, and supports any OpenAI-compatible endpoint when `LLM_API_KEY` is configured.

---

## Architecture

```mermaid
flowchart LR
    A["bot.py (CommunityBot)"] --> B["cogs/digest.py"]
    A --> C["cogs/anonymous.py"]
    B --> D["summarizer.py"]
    D -->|LLM_API_KEY set| E["OpenAI-Compatible API"]
    D -->|No API key / Fallback| F["Extractive Summarizer"]
    B --> G["Admin Channel Digest Embed"]
    C --> H["Persistent Letter Panel & DM Modals"]
```

```text
discord-daily-digest/
├── bot.py                 # Entrypoint, BotConfig, Intents & Cog loader
├── summarizer.py          # LLM + extractive fallback summarization engine
├── cogs/
│   ├── digest.py          # Scheduled daily digest task & /digest-* commands
│   └── anonymous.py       # Persistent anonymous letter panel & DM reply modals
├── .github/workflows/
│   └── ci.yml             # GitHub Actions CI (Ruff lint, compileall, pytest)
├── Dockerfile             # Production-ready slim Python container
├── requirements.txt       # Minimal runtime dependencies
├── .env.example           # Environment variable template
└── LICENSE                # MIT License
```

---

## Features

- **Scheduled Daily Digests:** Automatically scans configured channels (or all readable text channels) at `DIGEST_HOUR_UTC:DIGEST_MINUTE_UTC` and posts a structured embed to `ADMIN_CHANNEL_ID`.
- **LLM + Zero-API Fallback:** Uses any OpenAI-compatible chat completions API (`LLM_BASE_URL`, `LLM_MODEL`, `LLM_API_KEY`) and automatically falls back to a built-in extractive activity summary if no key is provided or an API call fails.
- **On-Demand Admin Controls:** Trigger summaries anytime with `/digest-now [hours]` (1–168 hours) and inspect live configuration with `/digest-status`.
- **Anonymous Letters with Persistent UI:** Deploy a pinned letter-box panel via `/편지함설치 <channel>` backed by `timeout=None` persistent views that survive bot restarts.
- **Automated Quality Checks:** Continuous integration via GitHub Actions runs `ruff` linting and Python 3.11 / 3.12 syntax verification on every push and pull request.

---

## Quick Start

### 1. Clone the repository

```bash
git clone https://github.com/hyoduck23-rgb/discord-daily-digest.git
cd discord-daily-digest
```

### 2. Set up a virtual environment & install dependencies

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

Copy `.env.example` to `.env` and fill in your settings:

```bash
cp .env.example .env
```

| Variable | Required | Default | Description |
| --- | --- | --- | --- |
| `DISCORD_TOKEN` | Yes | — | Discord Bot Token from the Developer Portal |
| `ADMIN_CHANNEL_ID` | Yes | — | Target text channel ID where daily digests are posted |
| `SOURCE_CHANNEL_IDS` | No | *(all readable)* | Comma-separated channel IDs to summarize |
| `DIGEST_HOUR_UTC` | No | `9` | Scheduled UTC hour (`0`–`23`) |
| `DIGEST_MINUTE_UTC` | No | `0` | Scheduled UTC minute (`0`–`59`) |
| `GUILD_ID` | No | *(global)* | Guild ID for instant slash command syncing during development |
| `LLM_API_KEY` | No | *(empty)* | OpenAI-compatible API key (uses extractive fallback when omitted) |
| `LLM_BASE_URL` | No | `https://api.openai.com/v1` | OpenAI-compatible API base URL |
| `LLM_MODEL` | No | `gpt-4o-mini` | Model identifier for LLM summarization |

### 4. Run the bot

```bash
python bot.py
```

### 5. Docker deployment

```bash
docker build -t discord-daily-digest .
docker run -d --name daily-digest-bot --env-file .env --restart unless-stopped discord-daily-digest
```

---

## Required Discord Intents & Permissions

In the **Discord Developer Portal → Bot → Privileged Gateway Intents**, enable:
- **Message Content Intent** (required to read channel messages for digests)
- **Server Members Intent** (required for user selection in anonymous letters)

Invite the bot with the following permissions:
- `View Channels`
- `Read Message History`
- `Send Messages`
- `Embed Links`
- `Manage Messages` *(optional, for pinning the anonymous letter panel)*

---

## Commands

| Command | Access | Description |
| --- | --- | --- |
| `/digest-now [hours]` | Administrator | Generates and posts a community digest for the last `hours` (`1`–`168`, default `24`) |
| `/digest-status` | Administrator | Displays the admin channel, UTC schedule, source channels, and summarizer mode |
| `/편지함설치 <channel>` | Administrator | Posts and pins the anonymous letter-box button panel in the selected channel |

---

## Development & CI

This repository uses GitHub Actions ([`.github/workflows/ci.yml`](.github/workflows/ci.yml)) to validate code quality on Python `3.11` and `3.12`:

```bash
pip install ruff pytest
ruff check .
python -m compileall -q .
```

---

## Roadmap

- [ ] Unit tests for `summarizer.py` chunking and fallback formatting
- [ ] Active thread scanning in addition to top-level text channels
- [ ] Configurable output language and prompt templates per channel
- [ ] `docker-compose.yml` for one-command self-hosting

---

## Contributing

Contributions, bug reports, and feature requests are welcome! Please open an issue first to discuss major changes.

1. Fork the repository
2. Create a feature branch (`git checkout -b feat/your-feature`)
3. Commit your changes (`git commit -m "feat: add your feature"`)
4. Push to the branch (`git push origin feat/your-feature`)
5. Open a Pull Request

---

## License

This project is licensed under the [MIT License](LICENSE).
