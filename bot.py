"""
discord-daily-digest
Unified Discord bot entrypoint loading Daily Digest and Anonymous Letter cogs.
"""

from __future__ import annotations

import logging
import os
from dataclasses import dataclass

import discord
from discord import app_commands
from discord.ext import commands
from dotenv import load_dotenv

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
)
logger = logging.getLogger("daily-digest")

EXTENSIONS = (
    "cogs.digest",
    "cogs.anonymous",
)


@dataclass(frozen=True)
class BotConfig:
    """Runtime configuration loaded from environment variables."""

    token: str
    admin_channel_id: int
    source_channel_ids: list[int]
    digest_hour_utc: int
    digest_minute_utc: int
    guild_id: int | None
    llm_api_key: str | None
    llm_base_url: str
    llm_model: str

    @classmethod
    def from_env(cls) -> BotConfig:
        load_dotenv()

        token = os.getenv("DISCORD_TOKEN", "").strip()
        if not token:
            raise RuntimeError("DISCORD_TOKEN is not set in the environment or .env file.")

        admin_raw = os.getenv("ADMIN_CHANNEL_ID", "").strip()
        if not admin_raw:
            raise RuntimeError("ADMIN_CHANNEL_ID is not set in the environment or .env file.")
        admin_channel_id = int(admin_raw)

        source_raw = os.getenv("SOURCE_CHANNEL_IDS", "").strip()
        source_channel_ids = [
            int(cid.strip()) for cid in source_raw.split(",") if cid.strip()
        ]

        digest_hour_utc = int(os.getenv("DIGEST_HOUR_UTC", "9").strip())
        digest_minute_utc = int(os.getenv("DIGEST_MINUTE_UTC", "0").strip())

        guild_raw = os.getenv("GUILD_ID", "").strip()
        guild_id = int(guild_raw) if guild_raw else None

        llm_api_key = os.getenv("LLM_API_KEY", "").strip() or None
        llm_base_url = os.getenv("LLM_BASE_URL", "https://api.openai.com/v1").strip()
        llm_model = os.getenv("LLM_MODEL", "gpt-4o-mini").strip()

        return cls(
            token=token,
            admin_channel_id=admin_channel_id,
            source_channel_ids=source_channel_ids,
            digest_hour_utc=digest_hour_utc,
            digest_minute_utc=digest_minute_utc,
            guild_id=guild_id,
            llm_api_key=llm_api_key,
            llm_base_url=llm_base_url,
            llm_model=llm_model,
        )


class CommunityBot(commands.Bot):
    """Main Discord bot client that loads feature cogs."""

    def __init__(self, config: BotConfig) -> None:
        intents = discord.Intents.default()
        intents.message_content = True
        intents.members = True
        intents.guilds = True
        super().__init__(command_prefix="!", intents=intents)
        self.config = config

    async def setup_hook(self) -> None:
        self.tree.on_error = self.on_app_command_error

        for ext in EXTENSIONS:
            await self.load_extension(ext)
            logger.info("Loaded extension: %s", ext)

        if self.config.guild_id:
            guild = discord.Object(id=self.config.guild_id)
            self.tree.copy_global_to(guild=guild)
            synced = await self.tree.sync(guild=guild)
            logger.info("Synced %d command(s) to guild %s.", len(synced), self.config.guild_id)
        else:
            synced = await self.tree.sync()
            logger.info("Synced %d global command(s).", len(synced))

    async def on_ready(self) -> None:
        assert self.user is not None
        logger.info("Logged in as %s (ID: %s)", self.user, self.user.id)

    async def on_app_command_error(
        self,
        interaction: discord.Interaction,
        error: app_commands.AppCommandError,
    ) -> None:
        if isinstance(error, app_commands.MissingPermissions):
            message = "You do not have permission to run this command."
        else:
            logger.exception("Unhandled application command error: %s", error)
            message = "An unexpected error occurred while executing this command."

        if interaction.response.is_done():
            await interaction.followup.send(message, ephemeral=True)
        else:
            await interaction.response.send_message(message, ephemeral=True)


def main() -> None:
    config = BotConfig.from_env()
    bot = CommunityBot(config=config)
    bot.run(config.token, log_handler=None)


if __name__ == "__main__":
    main()
