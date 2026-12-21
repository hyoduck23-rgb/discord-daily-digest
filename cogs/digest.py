"""
Daily Digest Cog for discord-daily-digest.
Collects recent messages from configured channels and posts a scheduled or on-demand summary.
"""

from __future__ import annotations

import logging
from datetime import datetime, time, timedelta, timezone

import discord
from discord import app_commands
from discord.ext import commands, tasks

from summarizer import ChannelMessages, summarize_digest

logger = logging.getLogger("daily-digest.cog")


class DigestCog(commands.Cog):
    """Cog handling scheduled and on-demand community digests."""

    def __init__(self, bot: commands.Bot) -> None:
        self.bot = bot
        self.config = bot.config  # type: ignore[attr-defined]
        digest_time = time(
            hour=self.config.digest_hour_utc,
            minute=self.config.digest_minute_utc,
            tzinfo=timezone.utc,
        )
        self.daily_digest_task.change_interval(time=digest_time)

    async def cog_load(self) -> None:
        if not self.daily_digest_task.is_running():
            self.daily_digest_task.start()

    async def cog_unload(self) -> None:
        if self.daily_digest_task.is_running():
            self.daily_digest_task.cancel()

    @tasks.loop(time=time(hour=9, minute=0, tzinfo=timezone.utc))
    async def daily_digest_task(self) -> None:
        """Scheduled task that posts the daily digest to the admin channel."""
        await self.run_and_post_digest(hours=24)

    @daily_digest_task.before_loop
    async def before_daily_digest(self) -> None:
        await self.bot.wait_until_ready()

    async def collect_messages(self, hours: int = 24) -> list[ChannelMessages]:
        """Collect non-bot messages from configured channels over the last N hours."""
        cutoff = datetime.now(timezone.utc) - timedelta(hours=hours)
        collected: list[ChannelMessages] = []

        target_channels: list[discord.TextChannel] = []
        if self.config.source_channel_ids:
            for cid in self.config.source_channel_ids:
                ch = self.bot.get_channel(cid)
                if isinstance(ch, discord.TextChannel):
                    target_channels.append(ch)
        else:
            for guild in self.bot.guilds:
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
        admin_channel = self.bot.get_channel(self.config.admin_channel_id)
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

    @app_commands.command(
        name="digest-now",
        description="Generate and post a community digest immediately (Admin only).",
    )
    @app_commands.default_permissions(administrator=True)
    @app_commands.checks.has_permissions(administrator=True)
    @app_commands.describe(hours="Number of past hours to summarize (default: 24)")
    async def digest_now(
        self,
        interaction: discord.Interaction,
        hours: app_commands.Range[int, 1, 168] = 24,
    ) -> None:
        await interaction.response.defer(ephemeral=True)
        _, status_msg = await self.run_and_post_digest(hours=hours)
        await interaction.followup.send(status_msg, ephemeral=True)

    @app_commands.command(
        name="digest-status",
        description="Show current daily digest configuration and schedule (Admin only).",
    )
    @app_commands.default_permissions(administrator=True)
    @app_commands.checks.has_permissions(administrator=True)
    async def digest_status(self, interaction: discord.Interaction) -> None:
        mode = f"LLM ({self.config.llm_model})" if self.config.llm_api_key else "Extractive fallback"
        sources = (
            ", ".join(f"<#{cid}>" for cid in self.config.source_channel_ids)
            if self.config.source_channel_ids
            else "All readable text channels"
        )
        embed = discord.Embed(
            title="Daily Digest Status",
            color=discord.Color.blurple(),
        )
        embed.add_field(name="Admin Channel", value=f"<#{self.config.admin_channel_id}>", inline=True)
        embed.add_field(
            name="Schedule (UTC)",
            value=f"{self.config.digest_hour_utc:02d}:{self.config.digest_minute_utc:02d} UTC",
            inline=True,
        )
        embed.add_field(name="Summarizer Mode", value=mode, inline=True)
        embed.add_field(name="Source Channels", value=sources, inline=False)
        await interaction.response.send_message(embed=embed, ephemeral=True)


async def setup(bot: commands.Bot) -> None:
    await bot.add_cog(DigestCog(bot))
