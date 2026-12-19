"""History-aware RAG generation using Groq + Chroma retrieval."""

from __future__ import annotations

import logging
from typing import Any

from langchain_groq import ChatGroq

from app.core.config import get_settings
from app.core.exceptions import (
    EmptyLLMResponseException,
    LLMRateLimitException,
    LLMServiceException,
    LLMTimeoutException,
    RetrievalException,
)
from app.rag.context_manager import format_history_for_prompt
from app.rag.prompt import RAG_PROMPT
from app.rag.retriever import get_retriever
from app.schemas.chat import ChatResponse, Source


logger = logging.getLogger(__name__)


def get_chat_llm() -> ChatGroq:
    settings = get_settings()
    return ChatGroq(
        model=settings.groq_chat_model,
        temperature=0,
    )


def retrieve_documents(question: str, document_id: str, k: int | None = None):
    settings = get_settings()
    retriever = get_retriever(
        document_id=document_id,
        k=k if k is not None else settings.chat_retrieval_k,
    )

    try:
        documents = retriever.invoke(question)
        logger.info(
            "Retrieved %s chunks for document_id=%s",
            len(documents),
            document_id,
        )
        return documents
    except Exception as error:
        logger.error("Chroma retrieval failed: %s", type(error).__name__)
        raise RetrievalException() from error


def ask_question(
    question: str,
    document_id: str,
    *,
    history: list[dict[str, str]] | None = None,
    retrieval_query: str | None = None,
    request_id: str | None = None,
) -> ChatResponse:
    """
    Run RAG for a question.

    `question` is the original user question (used in the final prompt).
    `retrieval_query` may be a rewritten standalone query for vector search.
    """

    history = history or []
    search_query = retrieval_query or question

    documents = retrieve_documents(search_query, document_id)
    context = "\n\n".join(document.page_content for document in documents)
    history_text = format_history_for_prompt(history)

    llm = get_chat_llm()
    prompt = RAG_PROMPT.invoke(
        {
            "history": history_text,
            "context": context or "(no retrieved document context)",
            "question": question,
        }
    )

    try:
        logger.info("Generating chat answer request_id=%s", request_id)
        response = llm.invoke(prompt)
    except Exception as error:
        mapped = _map_llm_error(error, request_id=request_id)
        raise mapped from error

    answer = _extract_text(response.content).strip()
    if not answer:
        raise EmptyLLMResponseException(request_id=request_id)

    sources: list[Source] = []
    for document in documents:
        page = document.metadata.get("page")
        if page is not None:
            sources.append(
                Source(
                    document=document.metadata.get("source", "Unknown"),
                    page=page + 1,
                )
            )

    return ChatResponse(
        answer=answer,
        sources=sources,
        session_id="",  # filled by service
        message_id="",
        request_id=request_id or "",
    )


def _map_llm_error(error: Exception, request_id: str | None = None) -> Exception:
    name = type(error).__name__.lower()
    message = str(error).lower()

    if "timeout" in name or "timeout" in message:
        return LLMTimeoutException(request_id=request_id)
    if "rate" in message or "429" in message or "resourceexhausted" in message:
        return LLMRateLimitException(request_id=request_id)

    logger.error("LLM generation failed: %s", type(error).__name__)
    return LLMServiceException(request_id=request_id)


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
