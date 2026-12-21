"""
Anonymous Letter Cog migrated from legacy discordbot.
Allows community members to send anonymous DM letters with one-time replies.
"""

from __future__ import annotations

import logging

import discord
from discord import app_commands
from discord.ext import commands

logger = logging.getLogger("daily-digest.anonymous")


async def safe_respond(
    interaction: discord.Interaction,
    content: str | None = None,
    embed: discord.Embed | None = None,
    ephemeral: bool = True,
) -> None:
    """Safely respond to an interaction using defer + followup."""
    try:
        if not interaction.response.is_done():
            await interaction.response.defer(ephemeral=ephemeral)
        await interaction.followup.send(content=content, embed=embed, ephemeral=ephemeral)
    except Exception as exc:
        logger.warning("safe_respond failed: %s", exc)


class LetterButtonView(discord.ui.View):
    """Persistent entry button for writing an anonymous letter."""

    def __init__(self) -> None:
        super().__init__(timeout=None)

    @discord.ui.button(
        label="익명 편지 쓰기 💌",
        style=discord.ButtonStyle.primary,
        custom_id="persistent_view:letter_button",
    )
    async def letter_button_callback(
        self,
        interaction: discord.Interaction,
        button: discord.ui.Button[LetterButtonView],
    ) -> None:
        try:
            view = RecipientSelectView()
            embed = discord.Embed(
                title="💌 수신자 선택",
                description="편지를 보낼 상대를 선택한 후, 아래 '편지 작성 ✍️' 버튼을 눌러 내용을 입력하세요.",
                color=discord.Color.blurple(),
            )
            await interaction.response.send_message(embed=embed, view=view, ephemeral=True)
        except Exception as exc:
            logger.exception("letter_button_callback error: %s", exc)
            await safe_respond(interaction, content="😥 수신자 선택 창을 띄우는 중 오류가 발생했어요.")


class RecipientSelect(discord.ui.UserSelect):
    """User select menu for choosing the letter recipient."""

    def __init__(self) -> None:
        super().__init__(placeholder="편지를 받을 사람을 선택하세요.", min_values=1, max_values=1)

    async def callback(self, interaction: discord.Interaction) -> None:
        try:
            target_user = self.values[0]

            if target_user.id == interaction.user.id:
                await safe_respond(interaction, content="😥 자기 자신에게는 편지를 보낼 수 없어요.")
                return
            if target_user.bot:
                await safe_respond(interaction, content="😥 봇에게는 편지를 보낼 수 없어요.")
                return

            if isinstance(self.view, RecipientSelectView):
                self.view.selected_user_id = target_user.id
            await safe_respond(
                interaction,
                content=f"✅ 수신자 선택 완료: {target_user.mention}\n이제 '편지 작성 ✍️' 버튼을 눌러주세요.",
            )
        except Exception as exc:
            logger.exception("RecipientSelect.callback error: %s", exc)
            await safe_respond(interaction, content=f"😥 선택 처리 중 오류가 발생했습니다: {exc}")


class RecipientSelectView(discord.ui.View):
    """Ephemeral view for selecting a recipient and opening the letter modal."""

    def __init__(self) -> None:
        super().__init__(timeout=180)
        self.selected_user_id: int | None = None
        self.add_item(RecipientSelect())

    @discord.ui.button(label="편지 작성 ✍️", style=discord.ButtonStyle.primary)
    async def open_letter_modal(
        self,
        interaction: discord.Interaction,
        button: discord.ui.Button[RecipientSelectView],
    ) -> None:
        try:
            if not self.selected_user_id:
                await safe_respond(interaction, content="😥 먼저 수신자를 선택해주세요.")
                return
            await interaction.response.send_modal(LetterContentModal(target_user_id=self.selected_user_id))
        except Exception as exc:
            logger.exception("open_letter_modal error: %s", exc)
            await safe_respond(interaction, content="😥 모달을 띄우는 중 오류가 발생했어요.")


class LetterContentModal(discord.ui.Modal, title="익명 편지 작성"):
    """Modal for composing an anonymous letter."""

    def __init__(self, target_user_id: int) -> None:
        super().__init__()
        self.target_user_id = target_user_id

    content: discord.ui.TextInput[LetterContentModal] = discord.ui.TextInput(
        label="편지 내용",
        style=discord.TextStyle.paragraph,
        placeholder="따뜻한 마음을 담아 편지를 작성해보세요...",
        required=True,
        max_length=1500,
    )

    async def on_submit(self, interaction: discord.Interaction) -> None:
        try:
            target_user = await interaction.client.fetch_user(self.target_user_id)

            embed = discord.Embed(
                title="💌 익명의 편지가 도착했어요!",
                description=self.content.value,
                color=discord.Color.blurple(),
            )
            embed.set_footer(text="아래 '답장하기' 버튼을 눌러 딱 한 번 답장할 수 있어요.")

            view = ReplyButtonView(original_sender_id=interaction.user.id)

            try:
                await target_user.send(embed=embed, view=view)
            except discord.Forbidden:
                await safe_respond(
                    interaction,
                    content=f"😥 {target_user.mention}님에게 편지를 보낼 수 없습니다. 상대방이 DM을 허용했는지 확인해주세요.",
                )
                return

            await safe_respond(interaction, content=f"✅ {target_user.mention}님에게 편지를 성공적으로 보냈습니다!")
        except Exception as exc:
            logger.exception("LetterContentModal.on_submit error: %s", exc)
            await safe_respond(interaction, content=f"😥 오류가 발생했습니다: {exc}")


class ReplyButtonView(discord.ui.View):
    """Reply button attached to received anonymous letter DMs."""

    def __init__(self, original_sender_id: int) -> None:
        super().__init__(timeout=None)
        self.original_sender_id = original_sender_id

    @discord.ui.button(
        label="답장하기 📬",
        style=discord.ButtonStyle.secondary,
        custom_id="persistent_view:reply_button",
    )
    async def reply_button_callback(
        self,
        interaction: discord.Interaction,
        button: discord.ui.Button[ReplyButtonView],
    ) -> None:
        try:
            await interaction.response.send_modal(ReplyModal(original_sender_id=self.original_sender_id))
        except Exception as exc:
            logger.exception("reply_button_callback error: %s", exc)
            await safe_respond(interaction, content="😥 모달을 띄우는 중 오류가 발생했어요.")


class ReplyModal(discord.ui.Modal, title="답장 작성"):
    """Modal for sending a one-time reply back to the original sender."""

    def __init__(self, original_sender_id: int) -> None:
        super().__init__()
        self.original_sender_id = original_sender_id

    content: discord.ui.TextInput[ReplyModal] = discord.ui.TextInput(
        label="답장 내용",
        style=discord.TextStyle.paragraph,
        placeholder="한 번만 보낼 수 있으니, 신중하게 작성해주세요.",
        required=True,
        max_length=1000,
    )

    async def on_submit(self, interaction: discord.Interaction) -> None:
        try:
            original_sender = await interaction.client.fetch_user(self.original_sender_id)

            embed = discord.Embed(
                title="📬 답장이 도착했어요!",
                description=self.content.value,
                color=discord.Color.green(),
            )
            embed.set_footer(text=f"From: {interaction.user.display_name} (익명)")

            try:
                await original_sender.send(embed=embed)
            except discord.Forbidden:
                await safe_respond(
                    interaction,
                    content="😥 답장을 보내는 데 실패했습니다. 상대방이 DM을 허용했는지 확인해주세요.",
                )
                return

            await safe_respond(interaction, content="✅ 답장을 성공적으로 보냈습니다!")
        except Exception as exc:
            logger.exception("ReplyModal.on_submit error: %s", exc)
            await safe_respond(interaction, content=f"😥 오류가 발생했습니다: {exc}")


class AnonymousCog(commands.Cog):
    """Cog for anonymous community letters."""

    def __init__(self, bot: commands.Bot) -> None:
        self.bot = bot

    async def cog_load(self) -> None:
        self.bot.add_view(LetterButtonView())

    @app_commands.command(
        name="편지함설치",
        description="지정한 채널에 익명 편지 쓰기 버튼을 설치하고 고정합니다.",
    )
    @app_commands.describe(channel="편지함을 설치할 텍스트 채널을 선택하세요.")
    @app_commands.default_permissions(administrator=True)
    @app_commands.checks.has_permissions(administrator=True)
    async def setup_letter_box(
        self,
        interaction: discord.Interaction,
        channel: discord.TextChannel,
    ) -> None:
        try:
            await interaction.response.defer(ephemeral=True)
            embed = discord.Embed(
                title="💌 익명 편지함",
                description=(
                    "아래 버튼을 눌러 서버의 다른 멤버에게 익명으로 편지를 보낼 수 있습니다.\n"
                    "편지와 답장은 모두 봇과의 DM을 통해 비밀리에 전달됩니다."
                ),
                color=discord.Color.gold(),
            )
            sent_message = await channel.send(embed=embed, view=LetterButtonView())
            try:
                await sent_message.pin()
                await interaction.followup.send(
                    content=f"✅ {channel.mention} 채널에 편지함을 성공적으로 설치하고 고정했습니다.",
                    ephemeral=True,
                )
            except discord.Forbidden:
                await interaction.followup.send(
                    content=f"✅ {channel.mention} 채널에 편지함을 설치했습니다. (핀 고정 권한이 없어 고정은 건너뜁니다.)",
                    ephemeral=True,
                )
        except discord.Forbidden:
            await safe_respond(
                interaction,
                content=f"😥 {channel.mention} 채널에 메시지를 보내거나 고정할 권한이 없습니다. 봇의 '메시지 관리' 권한을 확인해주세요.",
            )
        except Exception as exc:
            logger.exception("setup_letter_box error: %s", exc)
            await safe_respond(interaction, content=f"😥 오류가 발생했습니다: {exc}")


async def setup(bot: commands.Bot) -> None:
    await bot.add_cog(AnonymousCog(bot))
