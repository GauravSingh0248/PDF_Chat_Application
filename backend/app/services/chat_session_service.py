"""Business logic for chat session management."""

from __future__ import annotations

import logging
import re

from app.core.exceptions import (
    ChatSessionAccessDeniedException,
    ChatSessionNotFoundException,
    DocumentNotFoundException,
    DocumentNotReadyException,
    InvalidPaginationException,
)
from app.database import chat_message_repository, chat_session_repository
from app.database.document_repository import get_document
from app.schemas.chat_session import (
    ChatSessionCreateRequest,
    ChatSessionListResponse,
    ChatSessionResponse,
    ChatSessionUpdateRequest,
)


logger = logging.getLogger(__name__)


def generate_title_from_question(question: str, max_length: int = 60) -> str:
    """Derive a short session title from the first user question (no LLM)."""

    cleaned = re.sub(r"\s+", " ", (question or "").strip())
    if not cleaned:
        return "New chat"
    if len(cleaned) <= max_length:
        return cleaned
    truncated = cleaned[: max_length - 1].rsplit(" ", 1)[0]
    return f"{truncated or cleaned[: max_length - 1]}…"


def _validate_pagination(limit: int, offset: int) -> None:
    if limit < 1 or limit > 100 or offset < 0:
        raise InvalidPaginationException()


async def create_chat_session(
    *,
    user_id: str,
    request: ChatSessionCreateRequest,
) -> ChatSessionResponse:
    document = get_document(request.document_id)
    if document is None:
        raise DocumentNotFoundException()
    if document["status"] != "processed":
        raise DocumentNotReadyException()

    title = (request.title or "").strip() or "New chat"
    session = await chat_session_repository.create_session(
        user_id=user_id,
        document_id=request.document_id,
        title=title,
    )
    return ChatSessionResponse(**session)


async def list_chat_sessions(
    *,
    user_id: str,
    document_id: str | None = None,
    limit: int = 20,
    offset: int = 0,
) -> ChatSessionListResponse:
    _validate_pagination(limit, offset)

    if document_id:
        document = get_document(document_id)
        if document is None:
            raise DocumentNotFoundException()

    sessions, total = await chat_session_repository.list_sessions_for_user(
        user_id=user_id,
        document_id=document_id,
        limit=limit,
        offset=offset,
    )
    return ChatSessionListResponse(
        sessions=[ChatSessionResponse(**session) for session in sessions],
        total=total,
        limit=limit,
        offset=offset,
    )


async def get_chat_session(
    *,
    user_id: str,
    session_id: str,
) -> ChatSessionResponse:
    session = await chat_session_repository.get_session_by_id(session_id)
    if session is None:
        raise ChatSessionNotFoundException()
    if session["user_id"] != user_id:
        raise ChatSessionAccessDeniedException()
    return ChatSessionResponse(**session)


async def rename_chat_session(
    *,
    user_id: str,
    session_id: str,
    request: ChatSessionUpdateRequest,
) -> ChatSessionResponse:
    # Ownership check first for consistent 403 vs 404.
    existing = await chat_session_repository.get_session_by_id(session_id)
    if existing is None:
        raise ChatSessionNotFoundException()
    if existing["user_id"] != user_id:
        raise ChatSessionAccessDeniedException()

    updated = await chat_session_repository.update_session_title(
        session_id=session_id,
        user_id=user_id,
        title=request.title.strip(),
    )
    if updated is None:
        raise ChatSessionNotFoundException()
    return ChatSessionResponse(**updated)


async def delete_chat_session(*, user_id: str, session_id: str) -> None:
    existing = await chat_session_repository.get_session_by_id(session_id)
    if existing is None:
        raise ChatSessionNotFoundException()
    if existing["user_id"] != user_id:
        raise ChatSessionAccessDeniedException()

    await chat_message_repository.delete_messages_for_session(session_id)
    deleted = await chat_session_repository.delete_session(
        session_id=session_id,
        user_id=user_id,
    )
    if not deleted:
        raise ChatSessionNotFoundException()
    logger.info("Deleted session and messages session_id=%s", session_id)


async def mark_document_chats_unavailable(document_id: str) -> int:
    """
    Preserve chat history when a document is deleted.

    Marks sessions as unavailable for new RAG answers without deleting messages.
    """

    updated = await chat_session_repository.mark_sessions_document_unavailable(
        document_id
    )
    logger.info(
        "Preserved chat history for deleted document_id=%s (sessions marked=%s)",
        document_id,
        updated,
    )
    return updated
