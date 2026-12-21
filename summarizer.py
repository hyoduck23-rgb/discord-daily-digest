"""
Summarization utilities for discord-daily-digest.
Supports OpenAI-compatible LLM summarization with a built-in extractive fallback.
"""

from __future__ import annotations

import logging
import os
from collections import Counter
from dataclasses import dataclass

import httpx

logger = logging.getLogger("daily-digest.summarizer")


@dataclass(frozen=True)
class ChannelMessages:
    """Collected messages for a single channel or thread."""

    channel_name: str
    channel_id: int
    messages: list[str]
    authors: list[str]


async def summarize_digest(
    channels: list[ChannelMessages],
    hours: int,
    llm_api_key: str | None = None,
    llm_base_url: str = "https://api.openai.com/v1",
    llm_model: str = "gpt-4o-mini",
) -> str:
    """Summarize collected channel discussions using an LLM or extractive fallback."""
    total_messages = sum(len(c.messages) for c in channels)
    if total_messages == 0:
        return f"No community messages were recorded in the last {hours} hours."

    if llm_api_key:
        try:
            return await _summarize_with_llm(
                channels=channels,
                hours=hours,
                api_key=llm_api_key,
                base_url=llm_base_url,
                model=llm_model,
            )
        except Exception as exc:
            logger.warning("LLM summarization failed, falling back to extractive summary: %s", exc)

    return _extractive_fallback(channels, hours)


async def _summarize_with_llm(
    channels: list[ChannelMessages],
    hours: int,
    api_key: str,
    base_url: str,
    model: str,
) -> str:
    """Call an OpenAI-compatible chat completions endpoint to summarize discussions."""
    transcript_parts: list[str] = []
    for ch in channels:
        if not ch.messages:
            continue
        snippet = "\n".join(ch.messages[:60])
        transcript_parts.append(f"### #{ch.channel_name} ({len(ch.messages)} messages)\n{snippet}")

    transcript = "\n\n".join(transcript_parts)[:12000]
    prompt = (
        f"You are a community operations assistant. Summarize the key discussions, "
        f"questions, and notable issues from the last {hours} hours across these Discord channels. "
        f"Keep it concise, structured with bullet points by channel, and highlight anything needing moderator attention.\n\n"
        f"{transcript}"
    )

    url = f"{base_url.rstrip('/')}/chat/completions"
    headers = {
        "Authorization": f"Bearer {api_key}",
        "Content-Type": "application/json",
    }
    payload = {
        "model": model,
        "messages": [
            {"role": "system", "content": "You write concise daily community digests for Discord moderators."},
            {"role": "user", "content": prompt},
        ],
        "temperature": 0.3,
        "max_tokens": 900,
    }

    async with httpx.AsyncClient(timeout=30.0) as client:
        response = await client.post(url, headers=headers, json=payload)
        response.raise_for_status()
        data = response.json()
        return str(data["choices"][0]["message"]["content"]).strip()


def _extractive_fallback(channels: list[ChannelMessages], hours: int) -> str:
    """Generate a lightweight summary without an external LLM API."""
    lines: list[str] = [
        f"**Activity Overview (Last {hours}h)** — *Extractive mode (set `LLM_API_KEY` for AI summaries)*\n"
    ]
    for ch in channels:
        if not ch.messages:
            continue
        top_authors = ", ".join(f"{name} ({count})" for name, count in Counter(ch.authors).most_common(3))
        sample = ch.messages[-1]
        if len(sample) > 140:
            sample = sample[:137] + "..."
        lines.append(
            f"• **#{ch.channel_name}** — {len(ch.messages)} message(s) | Top contributors: {top_authors}\n"
            f"  Latest highlight: _{sample}_"
        )
    return "\n".join(lines)
