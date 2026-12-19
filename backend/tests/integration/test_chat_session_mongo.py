"""
Integration tests against MongoDB Atlas.

These tests create and delete temporary sessions/messages.
They skip automatically if MongoDB is unavailable.
"""

from __future__ import annotations

from uuid import uuid4

import pytest
from unittest.mock import patch

from app.core.config import get_settings
from app.core.exceptions import ChatSessionAccessDeniedException
from app.database.mongodb import close_mongodb, connect_mongodb
from app.schemas.chat_session import ChatSessionCreateRequest, ChatSessionUpdateRequest
from app.services import chat_session_service


pytestmark = pytest.mark.integration


@pytest.fixture
async def mongo_ready():
    get_settings.cache_clear()
    try:
        await close_mongodb()
        await connect_mongodb()
    except Exception as error:
        pytest.skip(f"MongoDB unavailable: {type(error).__name__}")
    try:
        yield
    finally:
        await close_mongodb()
        get_settings.cache_clear()


@pytest.mark.asyncio
async def test_session_lifecycle(mongo_ready):
    user_id = f"test-user-{uuid4()}"
    document_id = f"test-doc-{uuid4()}"

    with patch(
        "app.services.chat_session_service.get_document",
        return_value={
            "document_id": document_id,
            "filename": "test.pdf",
            "status": "processed",
        },
    ):
        created = await chat_session_service.create_chat_session(
            user_id=user_id,
            request=ChatSessionCreateRequest(document_id=document_id),
        )

        listed = await chat_session_service.list_chat_sessions(
            user_id=user_id,
            document_id=document_id,
        )
        assert listed.total >= 1
        assert any(item.session_id == created.session_id for item in listed.sessions)

        fetched = await chat_session_service.get_chat_session(
            user_id=user_id,
            session_id=created.session_id,
        )
        assert fetched.title == "New chat"

        renamed = await chat_session_service.rename_chat_session(
            user_id=user_id,
            session_id=created.session_id,
            request=ChatSessionUpdateRequest(title="Integration chat"),
        )
        assert renamed.title == "Integration chat"

        await chat_session_service.delete_chat_session(
            user_id=user_id,
            session_id=created.session_id,
        )

        listed_after = await chat_session_service.list_chat_sessions(
            user_id=user_id,
            document_id=document_id,
        )
        assert all(
            item.session_id != created.session_id for item in listed_after.sessions
        )


@pytest.mark.asyncio
async def test_isolation_between_users(mongo_ready):
    document_id = f"test-doc-{uuid4()}"
    owner = f"owner-{uuid4()}"
    other = f"other-{uuid4()}"

    with patch(
        "app.services.chat_session_service.get_document",
        return_value={
            "document_id": document_id,
            "filename": "test.pdf",
            "status": "processed",
        },
    ):
        created = await chat_session_service.create_chat_session(
            user_id=owner,
            request=ChatSessionCreateRequest(
                document_id=document_id,
                title="Owner chat",
            ),
        )

        with pytest.raises(ChatSessionAccessDeniedException):
            await chat_session_service.get_chat_session(
                user_id=other,
                session_id=created.session_id,
            )

        await chat_session_service.delete_chat_session(
            user_id=owner,
            session_id=created.session_id,
        )
