"""Contextual query rewriting using Groq."""

from __future__ import annotations

import logging
import re
from typing import Any

from langchain_groq import ChatGroq

from app.core.config import get_settings
from app.rag.context_manager import format_history_for_prompt


logger = logging.getLogger(__name__)

REWRITE_PROMPT = """
You rewrite follow-up questions into standalone search queries for document retrieval.

Rules:
- Preserve the user's original intent.
- Resolve pronouns and references using the conversation history.
- Do NOT answer the question.
- Do NOT invent facts that are not implied by the question or history.
- If the question is already standalone, return it unchanged.
- Return ONLY the rewritten question text with no quotes or explanation.

Conversation history:
{history}

Follow-up question:
{question}
""".strip()

FOLLOW_UP_HINT = re.compile(
    r"\b(it|its|this|that|these|those|they|them|their|above|previous|"
    r"same|explain more|why|how so|continue|types?|advantages?|disadvantages?|"
    r"examples?|elaborate|what about)\b",
    re.IGNORECASE,
)


def needs_rewrite(question: str, history: list[dict[str, str]]) -> bool:
    if not history:
        return False
    if len(question.split()) <= 8:
        return True
    return bool(FOLLOW_UP_HINT.search(question))


def rewrite_question(
    question: str,
    history: list[dict[str, str]],
) -> str:
    """
    Rewrite a contextual question into a standalone retrieval query.

    Falls back to the original question on any failure.
    """

    if not needs_rewrite(question, history):
        return question

    settings = get_settings()
    history_text = format_history_for_prompt(history)

    try:
        llm = ChatGroq(
            model=settings.groq_rewrite_model,
            temperature=0,
        )
        prompt = REWRITE_PROMPT.format(history=history_text, question=question)
        response = llm.invoke(prompt)
        content = _extract_text(response.content).strip()
        if not content:
            logger.warning("Query rewrite returned empty content; using original")
            return question

        logger.info("Rewrote follow-up question for retrieval")
        return content
    except Exception as error:
        logger.warning(
            "Query rewrite failed (%s); falling back to original question",
            type(error).__name__,
        )
        return question


def _extract_text(content: Any) -> str:
    if content is None:
        return ""
    if isinstance(content, str):
        return content
    if isinstance(content, list):
        parts: list[str] = []
        for item in content:
            if isinstance(item, str):
                parts.append(item)
            elif isinstance(item, dict) and "text" in item:
                parts.append(str(item["text"]))
            elif hasattr(item, "text"):
                parts.append(str(item.text))
        return "".join(parts)
    return str(content)
