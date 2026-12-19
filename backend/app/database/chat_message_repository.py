"""MongoDB repository for chat_messages."""

from __future__ import annotations

import logging
from datetime import datetime, timezone
from typing import Any, Optional
from uuid import uuid4

from pymongo import ASCENDING
from pymongo.errors import DuplicateKeyError, PyMongoError

from app.core.exceptions import (
    DuplicateChatRequestException,
    MessagePersistenceException,
    MongoOperationException,
)
from app.database.mongodb import CHAT_MESSAGES_COLLECTION, get_database


logger = logging.getLogger(__name__)


def _utcnow() -> datetime:
    return datetime.now(timezone.utc)


def _serialize(doc: dict[str, Any]) -> dict[str, Any]:
    return {
        "message_id": doc["_id"],
        "session_id": doc["session_id"],
        "role": doc["role"],
        "content": doc["content"],
        "sources": doc.get("sources") or [],
        "metadata": doc.get("metadata"),
        "request_id": doc.get("request_id"),
        "created_at": doc["created_at"],
    }


async def insert_message(
    *,
    session_id: str,
    role: str,
    content: str,
    sources: list[dict[str, Any]] | None = None,
    metadata: dict[str, Any] | None = None,
    request_id: str | None = None,
) -> dict[str, Any]:
    database = get_database()
    document = {
        "_id": str(uuid4()),
        "session_id": session_id,
        "role": role,
        "content": content,
        "sources": sources or [],
        "metadata": metadata,
        "request_id": request_id,
        "created_at": _utcnow(),
    }

    try:
        await database[CHAT_MESSAGES_COLLECTION].insert_one(document)
    except DuplicateKeyError as error:
        raise DuplicateChatRequestException(request_id=request_id) from error
    except PyMongoError as error:
        logger.error("Failed to persist chat message: %s", type(error).__name__)
        raise MessagePersistenceException(request_id=request_id) from error

    logger.debug(
        "Persisted message message_id=%s session_id=%s role=%s",
        document["_id"],
        session_id,
        role,
    )
    return _serialize(document)


async def get_message_by_request_id(
    *,
    session_id: str,
    request_id: str,
) -> Optional[dict[str, Any]]:
    database = get_database()
    try:
        doc = await database[CHAT_MESSAGES_COLLECTION].find_one(
            {
                "session_id": session_id,
                "request_id": request_id,
                "role": "assistant",
            }
        )
    except PyMongoError as error:
        logger.error("Failed to lookup request_id: %s", type(error).__name__)
        raise MongoOperationException(
            "Failed to check for duplicate chat request.",
            request_id=request_id,
        ) from error

    return _serialize(doc) if doc else None


async def list_messages(
    *,
    session_id: str,
    limit: int = 50,
    offset: int = 0,
) -> tuple[list[dict[str, Any]], int]:
    database = get_database()
    query = {"session_id": session_id}

    try:
        collection = database[CHAT_MESSAGES_COLLECTION]
        total = await collection.count_documents(query)
        cursor = (
            collection.find(query)
            .sort("created_at", ASCENDING)
            .skip(offset)
            .limit(limit)
        )
        docs = await cursor.to_list(length=limit)
    except PyMongoError as error:
        logger.error("Failed to list messages: %s", type(error).__name__)
        raise MongoOperationException("Failed to retrieve chat messages.") from error

    return [_serialize(doc) for doc in docs], total


async def get_recent_messages(
    *,
    session_id: str,
    limit: int,
) -> list[dict[str, Any]]:
    """Return the most recent messages in chronological order."""

    database = get_database()
    try:
        cursor = (
            database[CHAT_MESSAGES_COLLECTION]
            .find({"session_id": session_id})
            .sort("created_at", -1)
            .limit(limit)
        )
        docs = await cursor.to_list(length=limit)
    except PyMongoError as error:
        logger.error("Failed to load recent messages: %s", type(error).__name__)
        raise MongoOperationException("Failed to retrieve conversation history.") from error

    docs.reverse()
    return [_serialize(doc) for doc in docs]


async def delete_messages_for_session(session_id: str) -> int:
    database = get_database()
    try:
        result = await database[CHAT_MESSAGES_COLLECTION].delete_many(
            {"session_id": session_id}
        )
    except PyMongoError as error:
        logger.error("Failed to delete session messages: %s", type(error).__name__)
        raise MongoOperationException("Failed to delete chat messages.") from error

    return result.deleted_count


async def delete_messages_for_sessions(session_ids: list[str]) -> int:
    if not session_ids:
        return 0

    database = get_database()
    try:
        result = await database[CHAT_MESSAGES_COLLECTION].delete_many(
            {"session_id": {"$in": session_ids}}
        )
    except PyMongoError as error:
        logger.error(
            "Failed to delete messages for sessions: %s",
            type(error).__name__,
        )
        raise MongoOperationException("Failed to delete chat messages.") from error

    return result.deleted_count
