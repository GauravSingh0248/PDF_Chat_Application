"""MongoDB Atlas client lifecycle for conversation data."""

from __future__ import annotations

import logging
from typing import Optional

from pymongo import ASCENDING, DESCENDING, AsyncMongoClient
from pymongo.asynchronous.database import AsyncDatabase
from pymongo.errors import ConnectionFailure, OperationFailure, PyMongoError

from app.core.config import get_settings
from app.core.exceptions import MongoConnectionException


logger = logging.getLogger(__name__)

_client: Optional[AsyncMongoClient] = None
_database: Optional[AsyncDatabase] = None

CHAT_SESSIONS_COLLECTION = "chat_sessions"
CHAT_MESSAGES_COLLECTION = "chat_messages"


async def connect_mongodb() -> AsyncDatabase:
    """Create a shared AsyncMongoClient, verify connectivity, and ensure indexes."""

    global _client, _database

    if _database is not None:
        return _database

    settings = get_settings()
    settings.require_mongodb()

    logger.info(
        "Initializing MongoDB client (database=%s, timeouts=%sms/%sms)",
        settings.mongodb_database,
        settings.mongodb_connect_timeout_ms,
        settings.mongodb_server_selection_timeout_ms,
    )

    try:
        _client = AsyncMongoClient(
            settings.mongodb_uri,
            connectTimeoutMS=settings.mongodb_connect_timeout_ms,
            serverSelectionTimeoutMS=settings.mongodb_server_selection_timeout_ms,
        )
        await _client.admin.command("ping")
        _database = _client[settings.mongodb_database]
        await ensure_indexes(_database)
        logger.info("MongoDB connection verified and indexes ensured")
        return _database
    except (ConnectionFailure, OperationFailure, PyMongoError, ValueError) as error:
        _client = None
        _database = None
        logger.error("MongoDB initialization failed: %s", type(error).__name__)
        raise MongoConnectionException() from error


async def close_mongodb() -> None:
    """Close the shared MongoDB client on application shutdown."""

    global _client, _database

    if _client is not None:
        logger.info("Closing MongoDB client")
        await _client.close()

    _client = None
    _database = None


def get_database() -> AsyncDatabase:
    """Return the initialized database handle."""

    if _database is None:
        raise MongoConnectionException(
            "MongoDB is not initialized. The application may still be starting."
        )
    return _database


async def ensure_indexes(database: AsyncDatabase) -> None:
    """Create indexes required for session listing, messages, and deduplication."""

    sessions = database[CHAT_SESSIONS_COLLECTION]
    messages = database[CHAT_MESSAGES_COLLECTION]

    await sessions.create_index(
        [("user_id", ASCENDING), ("updated_at", DESCENDING)],
        name="user_updated_at_idx",
    )
    await sessions.create_index(
        [("user_id", ASCENDING), ("document_id", ASCENDING), ("updated_at", DESCENDING)],
        name="user_document_updated_at_idx",
    )
    await sessions.create_index(
        [("document_id", ASCENDING)],
        name="document_id_idx",
    )

    await messages.create_index(
        [("session_id", ASCENDING), ("created_at", ASCENDING)],
        name="session_created_at_idx",
    )
    await messages.create_index(
        [("session_id", ASCENDING), ("request_id", ASCENDING)],
        name="session_request_id_unique_idx",
        unique=True,
        partialFilterExpression={"request_id": {"$type": "string"}},
    )
