# discord-daily-digest

A lightweight, self-hosted Discord bot that collects daily community discussions across channels and posts a structured summary to your moderation channel.

## Features

- **Automated Daily Schedule:** Runs every day at a configurable UTC time (`DIGEST_HOUR_UTC` / `DIGEST_MINUTE_UTC`).
- **Flexible Summarization:** Supports any OpenAI-compatible LLM API (`LLM_API_KEY`) and includes a **zero-API extractive fallback** out of the box.
- **On-Demand Triggers:** Run `/digest-now` anytime to summarize the last 1–168 hours.
- **Status Inspection:** Use `/digest-status` to verify target channels, schedule, and summarizer mode.

## Screenshots

> _Add screenshots of your daily digest embed and `/digest-status` output here._

## Requirements

- Python 3.10 or higher
- Enable **Message Content Intent** in the Discord Developer Portal (**Bot → Privileged Gateway Intents**).
- Bot Permissions: `View Channels`, `Read Message History`, `Send Messages`, `Embed Links`.

## Installation & Local Setup

1. **Clone the repository**
   ```bash
   git clone https://github.com/hyoduck23-rgb/discord-daily-digest.git
   cd discord-daily-digest
   ```

2. **Create a virtual environment & install dependencies**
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

3. **Configure `.env`**
   ```bash
   cp .env.example .env
   ```
   Fill in `DISCORD_TOKEN` and `ADMIN_CHANNEL_ID` (and optionally `LLM_API_KEY` for AI-powered summaries).

4. **Run the bot**
   ```bash
   python bot.py
   ```

## Docker Deployment

```bash
docker build -t discord-daily-digest .
docker run -d --name daily-digest-bot --env-file .env --restart unless-stopped discord-daily-digest
```

## Commands

| Command | Access | Description |
| --- | --- | --- |
| `/digest-now [hours]` | Administrator | Immediately generates and posts a digest for the last `hours` (default: 24) |
| `/digest-status` | Administrator | Displays the current schedule, channels, and summarizer mode |

## License

This project is licensed under the [MIT License](LICENSE).
