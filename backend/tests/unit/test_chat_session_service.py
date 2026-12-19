import pytest
from unittest.mock import AsyncMock, patch

from app.core.exceptions import (
    ChatSessionAccessDeniedException,
    ChatSessionNotFoundException,
    DocumentNotFoundException,
    DocumentNotReadyException,
)
from app.schemas.chat_session import ChatSessionCreateRequest, ChatSessionUpdateRequest
from app.services import chat_session_service


@pytest.mark.asyncio
async def test_create_session_requires_processed_document():
    request = ChatSessionCreateRequest(document_id="doc-1")

    with patch(
        "app.services.chat_session_service.get_document",
        return_value=None,
    ):
        with pytest.raises(DocumentNotFoundException):
            await chat_session_service.create_chat_session(
                user_id="user-1",
                request=request,
            )

    with patch(
        "app.services.chat_session_service.get_document",
        return_value={"document_id": "doc-1", "status": "processing"},
    ):
        with pytest.raises(DocumentNotReadyException):
            await chat_session_service.create_chat_session(
                user_id="user-1",
                request=request,
            )


@pytest.mark.asyncio
async def test_create_session_success():
    request = ChatSessionCreateRequest(document_id="doc-1", title="DBMS")

    with patch(
        "app.services.chat_session_service.get_document",
        return_value={"document_id": "doc-1", "status": "processed"},
    ), patch(
        "app.services.chat_session_service.chat_session_repository.create_session",
        new_callable=AsyncMock,
        return_value={
            "session_id": "s1",
            "user_id": "user-1",
            "document_id": "doc-1",
            "title": "DBMS",
            "summary": None,
            "document_available": True,
            "created_at": "2026-01-01T00:00:00Z",
            "updated_at": "2026-01-01T00:00:00Z",
        },
    ):
        result = await chat_session_service.create_chat_session(
            user_id="user-1",
            request=request,
        )

    assert result.session_id == "s1"
    assert result.title == "DBMS"
    assert result.document_available is True


@pytest.mark.asyncio
async def test_get_session_ownership():
    with patch(
        "app.services.chat_session_service.chat_session_repository.get_session_by_id",
        new_callable=AsyncMock,
        return_value={
            "session_id": "s1",
            "user_id": "owner",
            "document_id": "doc-1",
            "title": "Chat",
            "summary": None,
            "created_at": "2026-01-01T00:00:00Z",
            "updated_at": "2026-01-01T00:00:00Z",
        },
    ):
        with pytest.raises(ChatSessionAccessDeniedException):
            await chat_session_service.get_chat_session(
                user_id="intruder",
                session_id="s1",
            )


@pytest.mark.asyncio
async def test_rename_missing_session():
    with patch(
        "app.services.chat_session_service.chat_session_repository.get_session_by_id",
        new_callable=AsyncMock,
        return_value=None,
    ):
        with pytest.raises(ChatSessionNotFoundException):
            await chat_session_service.rename_chat_session(
                user_id="user-1",
                session_id="missing",
                request=ChatSessionUpdateRequest(title="New title"),
            )


@pytest.mark.asyncio
async def test_delete_session_removes_messages():
    with patch(
        "app.services.chat_session_service.chat_session_repository.get_session_by_id",
        new_callable=AsyncMock,
        return_value={
            "session_id": "s1",
            "user_id": "user-1",
            "document_id": "doc-1",
            "title": "Chat",
            "summary": None,
            "created_at": "2026-01-01T00:00:00Z",
            "updated_at": "2026-01-01T00:00:00Z",
        },
    ), patch(
        "app.services.chat_session_service.chat_message_repository.delete_messages_for_session",
        new_callable=AsyncMock,
        return_value=2,
    ) as delete_messages, patch(
        "app.services.chat_session_service.chat_session_repository.delete_session",
        new_callable=AsyncMock,
        return_value=True,
    ):
        await chat_session_service.delete_chat_session(
            user_id="user-1",
            session_id="s1",
        )

    delete_messages.assert_awaited_once_with("s1")
