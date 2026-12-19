"""Conversational RAG service with persistent chat history."""

from __future__ import annotations

import asyncio
import logging
import time

from app.core.exceptions import (
    ChatSessionAccessDeniedException,
    ChatSessionNotFoundException,
    DocumentNotFoundException,
    DocumentNotReadyException,
    DuplicateChatRequestException,
    EmptyQuestionException,
    InvalidPaginationException,
)
from app.database import chat_message_repository, chat_session_repository
from app.database.document_repository import get_document
from app.rag.chain import ask_question
from app.rag.context_manager import select_conversation_context
from app.rag.query_rewriter import rewrite_question
from app.schemas.chat import ChatRequest, ChatResponse, Source
from app.schemas.chat_message import ChatMessageListResponse, ChatMessageResponse
from app.services.chat_session_service import generate_title_from_question


logger = logging.getLogger(__name__)


async def get_session_messages(
    *,
    user_id: str,
    session_id: str,
    limit: int = 50,
    offset: int = 0,
) -> ChatMessageListResponse:
    if limit < 1 or limit > 200 or offset < 0:
        raise InvalidPaginationException()

    session = await chat_session_repository.get_session_by_id(session_id)
    if session is None:
        raise ChatSessionNotFoundException()
    if session["user_id"] != user_id:
        raise ChatSessionAccessDeniedException()

    messages, total = await chat_message_repository.list_messages(
        session_id=session_id,
        limit=limit,
        offset=offset,
    )
    return ChatMessageListResponse(
        messages=[ChatMessageResponse(**message) for message in messages],
        total=total,
        limit=limit,
        offset=offset,
    )


async def send_chat_message(
    *,
    user_id: str,
    request: ChatRequest,
) -> ChatResponse:
    started = time.perf_counter()
    question = request.question.strip()
    request_id = request.request_id.strip()

    if not question:
        raise EmptyQuestionException(request_id=request_id)

    session = await chat_session_repository.get_session_by_id(request.session_id)
    if session is None:
        raise ChatSessionNotFoundException(request_id=request_id)
    if session["user_id"] != user_id:
        raise ChatSessionAccessDeniedException(request_id=request_id)

    document = get_document(session["document_id"])
    if document is None:
        raise DocumentNotFoundException(request_id=request_id)
    if document["status"] != "processed":
        raise DocumentNotReadyException(request_id=request_id)

    # Idempotent retry: return the previously stored assistant reply.
    existing = await chat_message_repository.get_message_by_request_id(
        session_id=request.session_id,
        request_id=request_id,
    )
    if existing is not None:
        logger.info(
            "Duplicate chat request served from history request_id=%s session_id=%s",
            request_id,
            request.session_id,
        )
        return ChatResponse(
            answer=existing["content"],
            sources=[Source(**source) for source in existing.get("sources") or []],
            session_id=request.session_id,
            message_id=existing["message_id"],
            request_id=request_id,
            rewritten_question=(existing.get("metadata") or {}).get(
                "rewritten_question"
            ),
        )

    recent = await chat_message_repository.get_recent_messages(
        session_id=request.session_id,
        limit=40,
    )
    history = select_conversation_context(recent)

    rewritten = await asyncio.to_thread(rewrite_question, question, history)

    rag_result = await asyncio.to_thread(
        ask_question,
        question,
        session["document_id"],
        history=history,
        retrieval_query=rewritten,
        request_id=request_id,
    )

    # Persist user message first (no request_id unique constraint on user rows).
    await chat_message_repository.insert_message(
        session_id=request.session_id,
        role="user",
        content=question,
        metadata={
            "rewritten_question": rewritten if rewritten != question else None,
        },
    )

    try:
        assistant_message = await chat_message_repository.insert_message(
            session_id=request.session_id,
            role="assistant",
            content=rag_result.answer,
            sources=[source.model_dump() for source in rag_result.sources],
            metadata={
                "rewritten_question": rewritten if rewritten != question else None,
                "model": "groq",
            },
            request_id=request_id,
        )
    except DuplicateChatRequestException:
        # Concurrent duplicate request_id: return the winner's stored reply.
        existing = await chat_message_repository.get_message_by_request_id(
            session_id=request.session_id,
            request_id=request_id,
        )
        if existing is not None:
            return ChatResponse(
                answer=existing["content"],
                sources=[
                    Source(**source) for source in existing.get("sources") or []
                ],
                session_id=request.session_id,
                message_id=existing["message_id"],
                request_id=request_id,
                rewritten_question=(existing.get("metadata") or {}).get(
                    "rewritten_question"
                ),
            )
        raise

    title_update = None
    if session["title"] in {"", "New chat"} and not recent:
        title_update = generate_title_from_question(question)

    await chat_session_repository.touch_session(
        session_id=request.session_id,
        title=title_update,
    )

    elapsed_ms = int((time.perf_counter() - started) * 1000)
    logger.info(
        "Chat completed session_id=%s request_id=%s duration_ms=%s",
        request.session_id,
        request_id,
        elapsed_ms,
    )

    return ChatResponse(
        answer=rag_result.answer,
        sources=rag_result.sources,
        session_id=request.session_id,
        message_id=assistant_message["message_id"],
        request_id=request_id,
        rewritten_question=rewritten if rewritten != question else None,
    )
