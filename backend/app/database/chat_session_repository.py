"""MongoDB repository for chat_sessions."""

from __future__ import annotations

import logging
from datetime import datetime, timezone
from typing import Any, Optional
from uuid import uuid4

from pymongo import DESCENDING, ReturnDocument
from pymongo.errors import DuplicateKeyError, PyMongoError

from app.core.exceptions import MongoOperationException
from app.database.mongodb import CHAT_SESSIONS_COLLECTION, get_database


logger = logging.getLogger(__name__)


def _utcnow() -> datetime:
    return datetime.now(timezone.utc)


def _serialize(doc: dict[str, Any]) -> dict[str, Any]:
    return {
        "session_id": doc["_id"],
        "user_id": doc["user_id"],
        "document_id": doc["document_id"],
        "title": doc.get("title") or "New chat",
        "summary": doc.get("summary"),
        "document_available": doc.get("document_available", True),
        "created_at": doc["created_at"],
        "updated_at": doc["updated_at"],
    }


async def create_session(
    *,
    user_id: str,
    document_id: str,
    title: str = "New chat",
    summary: str | None = None,
) -> dict[str, Any]:
    database = get_database()
    now = _utcnow()
    document = {
        "_id": str(uuid4()),
        "user_id": user_id,
        "document_id": document_id,
        "title": title,
        "summary": summary,
        "created_at": now,
        "updated_at": now,
    }

    try:
        await database[CHAT_SESSIONS_COLLECTION].insert_one(document)
    except PyMongoError as error:
        logger.error("Failed to create chat session: %s", type(error).__name__)
        raise MongoOperationException("Failed to create chat session.") from error

    logger.info(
        "Created chat session session_id=%s document_id=%s user_id=%s",
        document["_id"],
        document_id,
        user_id,
    )
    return _serialize(document)


async def get_session_by_id(session_id: str) -> Optional[dict[str, Any]]:
    database = get_database()
    try:
        doc = await database[CHAT_SESSIONS_COLLECTION].find_one({"_id": session_id})
    except PyMongoError as error:
        logger.error("Failed to fetch chat session: %s", type(error).__name__)
        raise MongoOperationException("Failed to retrieve chat session.") from error

    return _serialize(doc) if doc else None


async def list_sessions_for_user(
    *,
    user_id: str,
    document_id: str | None = None,
    limit: int = 20,
    offset: int = 0,
) -> tuple[list[dict[str, Any]], int]:
    database = get_database()
    query: dict[str, Any] = {"user_id": user_id}
    if document_id:
        query["document_id"] = document_id

    try:
        collection = database[CHAT_SESSIONS_COLLECTION]
        total = await collection.count_documents(query)
        cursor = (
            collection.find(query)
            .sort("updated_at", DESCENDING)
            .skip(offset)
            .limit(limit)
        )
        docs = await cursor.to_list(length=limit)
    except PyMongoError as error:
        logger.error("Failed to list chat sessions: %s", type(error).__name__)
        raise MongoOperationException("Failed to list chat sessions.") from error

    return [_serialize(doc) for doc in docs], total


async def update_session_title(
    *,
    session_id: str,
    user_id: str,
    title: str,
) -> Optional[dict[str, Any]]:
    database = get_database()
    try:
        doc = await database[CHAT_SESSIONS_COLLECTION].find_one_and_update(
            {"_id": session_id, "user_id": user_id},
            {
                "$set": {
                    "title": title,
                    "updated_at": _utcnow(),
                }
            },
            return_document=ReturnDocument.AFTER,
        )
    except PyMongoError as error:
        logger.error("Failed to rename chat session: %s", type(error).__name__)
        raise MongoOperationException("Failed to rename chat session.") from error

    return _serialize(doc) if doc else None


async def touch_session(
    *,
    session_id: str,
    title: str | None = None,
) -> None:
    database = get_database()
    update: dict[str, Any] = {"updated_at": _utcnow()}
    if title:
        update["title"] = title

    try:
        await database[CHAT_SESSIONS_COLLECTION].update_one(
            {"_id": session_id},
            {"$set": update},
        )
    except PyMongoError as error:
        logger.error("Failed to update session activity: %s", type(error).__name__)
        raise MongoOperationException("Failed to update chat session.") from error


async def delete_session(*, session_id: str, user_id: str) -> bool:
    database = get_database()
    try:
        result = await database[CHAT_SESSIONS_COLLECTION].delete_one(
            {"_id": session_id, "user_id": user_id}
        )
    except PyMongoError as error:
        logger.error("Failed to delete chat session: %s", type(error).__name__)
        raise MongoOperationException("Failed to delete chat session.") from error

    deleted = result.deleted_count > 0
    if deleted:
        logger.info("Deleted chat session session_id=%s", session_id)
    return deleted


async def mark_sessions_document_unavailable(document_id: str) -> int:
    """
    Keep chat history when a document is deleted.

    Marks related sessions so clients can show that the source PDF
    is no longer available for new RAG answers.
    """

    database = get_database()
    try:
        result = await database[CHAT_SESSIONS_COLLECTION].update_many(
            {"document_id": document_id},
            {
                "$set": {
                    "document_available": False,
                    "document_unavailable_at": _utcnow(),
                    "updated_at": _utcnow(),
                }
            },
        )
        logger.info(
            "Marked %s chat sessions unavailable for document_id=%s",
            result.modified_count,
            document_id,
        )
        return result.modified_count
    except PyMongoError as error:
        logger.error(
            "Failed to mark sessions unavailable for document: %s",
            type(error).__name__,
        )
        raise MongoOperationException(
            "Failed to update chat sessions after document deletion."
        ) from error
