"""Conversation context selection (sliding window + token budget)."""

from __future__ import annotations

import logging
from typing import Any

from app.core.config import get_settings


logger = logging.getLogger(__name__)


def estimate_tokens(text: str) -> int:
    """Lightweight token estimate (~4 chars/token). Avoids extra tokenizer deps."""

    if not text:
        return 0
    return max(1, len(text) // 4)


def select_conversation_context(
    messages: list[dict[str, Any]],
    *,
    max_turns: int | None = None,
    token_budget: int | None = None,
) -> list[dict[str, str]]:
    """
    Build short-term memory from recent complete turns.

    - Keeps chronological order
    - Skips incomplete/failed assistant placeholders
    - Applies a sliding window of conversation turns
    - Trims oldest turns if the token budget is exceeded
    """

    settings = get_settings()
    max_turns = max_turns if max_turns is not None else settings.chat_history_max_turns
    token_budget = (
        token_budget
        if token_budget is not None
        else settings.chat_context_token_budget
    )

    cleaned: list[dict[str, str]] = []
    for message in messages:
        role = message.get("role")
        content = (message.get("content") or "").strip()
        if role not in {"user", "assistant"} or not content:
            continue
        cleaned.append({"role": role, "content": content})

    # Pair into turns ending at assistant replies when possible, then take last N turns.
    turns: list[list[dict[str, str]]] = []
    current: list[dict[str, str]] = []
    for message in cleaned:
        current.append(message)
        if message["role"] == "assistant":
            turns.append(current)
            current = []
    if current:
        turns.append(current)

    selected_turns = turns[-max_turns:] if max_turns > 0 else []
    selected = [item for turn in selected_turns for item in turn]

    # Trim from the oldest end until within budget.
    while selected and _messages_token_count(selected) > token_budget:
        selected = selected[1:]

    logger.debug(
        "Selected %s context messages (~%s tokens, budget=%s, max_turns=%s)",
        len(selected),
        _messages_token_count(selected),
        token_budget,
        max_turns,
    )
    return selected


def format_history_for_prompt(messages: list[dict[str, str]]) -> str:
    if not messages:
        return "(no prior conversation)"

    lines: list[str] = []
    for message in messages:
        label = "User" if message["role"] == "user" else "Assistant"
        lines.append(f"{label}: {message['content']}")
    return "\n".join(lines)


def _messages_token_count(messages: list[dict[str, str]]) -> int:
    return sum(estimate_tokens(message["content"]) for message in messages)
