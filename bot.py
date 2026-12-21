"""
discord-daily-digest
A lightweight, self-hosted Discord bot that summarizes daily community discussions
and posts a digest to your moderation channel.
"""

from __future__ import annotations

import logging
import os
from dataclasses import dataclass
from datetime import datetime, time, timedelta, timezone

import discord
from discord import app_commands
from discord.ext import commands, tasks
from dotenv import load_dotenv

from summarizer import ChannelMessages, summarize_digest

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
)
logger = logging.getLogger("daily-digest")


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


class DailyDigestBot(commands.Bot):
    """Discord bot that collects and summarizes daily channel activity."""

    def __init__(self, config: BotConfig) -> None:
        intents = discord.Intents.default()
        intents.message_content = True
        intents.guilds = True
        super().__init__(command_prefix="!", intents=intents)
        self.config = config
        self._digest_time = time(
            hour=config.digest_hour_utc,
            minute=config.digest_minute_utc,
            tzinfo=timezone.utc,
        )
        self.daily_digest_task.change_interval(time=self._digest_time)

    async def setup_hook(self) -> None:
        self.tree.on_error = self.on_app_command_error

        if self.config.guild_id:
            guild = discord.Object(id=self.config.guild_id)
            self.tree.copy_global_to(guild=guild)
            synced = await self.tree.sync(guild=guild)
            logger.info("Synced %d command(s) to guild %s.", len(synced), self.config.guild_id)
        else:
            synced = await self.tree.sync()
            logger.info("Synced %d global command(s).", len(synced))

        if not self.daily_digest_task.is_running():
            self.daily_digest_task.start()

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

    @tasks.loop(time=time(hour=9, minute=0, tzinfo=timezone.utc))
    async def daily_digest_task(self) -> None:
        """Scheduled task that posts the daily digest to the admin channel."""
        await self.run_and_post_digest(hours=24)

    @daily_digest_task.before_loop
    async def before_daily_digest(self) -> None:
        await self.wait_until_ready()

    async def collect_messages(self, hours: int = 24) -> list[ChannelMessages]:
        """Collect non-bot messages from configured channels over the last N hours."""
        cutoff = datetime.now(timezone.utc) - timedelta(hours=hours)
        collected: list[ChannelMessages] = []

        target_channels: list[discord.TextChannel] = []
        if self.config.source_channel_ids:
            for cid in self.config.source_channel_ids:
                ch = self.get_channel(cid)
                if isinstance(ch, discord.TextChannel):
                    target_channels.append(ch)
        else:
            for guild in self.guilds:
                for ch in guild.text_channels:
                    if ch.id != self.config.admin_channel_id:
                        target_channels.append(ch)

        for channel in target_channels:
            msgs: list[str] = []
            authors: list[str] = []
            try:
                async for msg in channel.history(after=cutoff, limit=200, oldest_first=True):
                    if msg.author.bot or not msg.content.strip():
                        continue
                    msgs.append(f"{msg.author.display_name}: {msg.content.strip()}")
                    authors.append(msg.author.display_name)
            except discord.Forbidden:
                logger.warning("Missing permission to read history in #%s (%s).", channel.name, channel.id)
                continue
            except discord.HTTPException as exc:
                logger.warning("Failed to fetch history in #%s: %s", channel.name, exc)
                continue

            if msgs:
                collected.append(
                    ChannelMessages(
                        channel_name=channel.name,
                        channel_id=channel.id,
                        messages=msgs,
                        authors=authors,
                    )
                )

        return collected

    async def run_and_post_digest(self, hours: int = 24) -> tuple[bool, str]:
        """Generate the digest and post it to ADMIN_CHANNEL_ID."""
        admin_channel = self.get_channel(self.config.admin_channel_id)
        if not isinstance(admin_channel, discord.TextChannel):
            msg = f"Admin channel {self.config.admin_channel_id} not found or is not a text channel."
            logger.error(msg)
            return False, msg

        channels = await self.collect_messages(hours=hours)
        summary = await summarize_digest(
            channels=channels,
            hours=hours,
            llm_api_key=self.config.llm_api_key,
            llm_base_url=self.config.llm_base_url,
            llm_model=self.config.llm_model,
        )

        total_msgs = sum(len(c.messages) for c in channels)
        embed = discord.Embed(
            title=f"Daily Community Digest (Last {hours}h)",
            description=summary[:4096],
            color=discord.Color.gold(),
            timestamp=datetime.now(timezone.utc),
        )
        embed.set_footer(text=f"Channels scanned: {len(channels)} | Total messages: {total_msgs}")

        try:
            await admin_channel.send(embed=embed)
            return True, f"Digest posted to {admin_channel.mention} ({total_msgs} messages summarized)."
        except discord.Forbidden:
            return False, "Missing permission to send messages in the admin channel."
        except discord.HTTPException as exc:
            logger.exception("Failed to post digest: %s", exc)
            return False, "Failed to post digest due to a Discord API error."


def register_commands(bot: DailyDigestBot) -> None:
    """Register slash commands for manual digest triggers and status checks."""

    @bot.tree.command(
        name="digest-now",
        description="Generate and post a community digest immediately (Admin only).",
    )
    @app_commands.default_permissions(administrator=True)
    @app_commands.checks.has_permissions(administrator=True)
    @app_commands.describe(hours="Number of past hours to summarize (default: 24)")
    async def digest_now(
        interaction: discord.Interaction,
        hours: app_commands.Range[int, 1, 168] = 24,
    ) -> None:
        await interaction.response.defer(ephemeral=True)
        ok, status_msg = await bot.run_and_post_digest(hours=hours)
        await interaction.followup.send(status_msg, ephemeral=True)

    @bot.tree.command(
        name="digest-status",
        description="Show current daily digest configuration and schedule (Admin only).",
    )
    @app_commands.default_permissions(administrator=True)
    @app_commands.checks.has_permissions(administrator=True)
    async def digest_status(interaction: discord.Interaction) -> None:
        mode = f"LLM ({bot.config.llm_model})" if bot.config.llm_api_key else "Extractive fallback"
        sources = (
            ", ".join(f"<#{cid}>" for cid in bot.config.source_channel_ids)
            if bot.config.source_channel_ids
            else "All readable text channels"
        )
        embed = discord.Embed(
            title="Daily Digest Status",
            color=discord.Color.blurple(),
        )
        embed.add_field(name="Admin Channel", value=f"<#{bot.config.admin_channel_id}>", inline=True)
        embed.add_field(
            name="Schedule (UTC)",
            value=f"{bot.config.digest_hour_utc:02d}:{bot.config.digest_minute_utc:02d} UTC",
            inline=True,
        )
        embed.add_field(name="Summarizer Mode", value=mode, inline=True)
        embed.add_field(name="Source Channels", value=sources, inline=False)
        await interaction.response.send_message(embed=embed, ephemeral=True)


def main() -> None:
    config = BotConfig.from_env()
    bot = DailyDigestBot(config=config)
    register_commands(bot)
    bot.run(config.token, log_handler=None)


if __name__ == "__main__":
    main()
