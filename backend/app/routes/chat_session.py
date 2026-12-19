from typing import Optional

from fastapi import APIRouter, Depends, Query

from app.core.dependencies import get_current_user_id
from app.schemas.chat_message import ChatMessageListResponse
from app.schemas.chat_session import (
    ChatSessionCreateRequest,
    ChatSessionListResponse,
    ChatSessionResponse,
    ChatSessionUpdateRequest,
)
from app.services import chat_service, chat_session_service


router = APIRouter(
    prefix="/api/chat/sessions",
    tags=["Chat Sessions"],
)


@router.post(
    "",
    response_model=ChatSessionResponse,
    summary="Create a chat session for a processed document",
)
async def create_session(
    request: ChatSessionCreateRequest,
    user_id: str = Depends(get_current_user_id),
):
    return await chat_session_service.create_chat_session(
        user_id=user_id,
        request=request,
    )


@router.get(
    "",
    response_model=ChatSessionListResponse,
    summary="List chat sessions for the current user",
)
async def list_sessions(
    document_id: Optional[str] = Query(
        default=None,
        description="Optional filter by document",
    ),
    limit: int = Query(default=20, ge=1, le=100),
    offset: int = Query(default=0, ge=0),
    user_id: str = Depends(get_current_user_id),
):
    return await chat_session_service.list_chat_sessions(
        user_id=user_id,
        document_id=document_id,
        limit=limit,
        offset=offset,
    )


@router.get(
    "/{session_id}",
    response_model=ChatSessionResponse,
    summary="Get chat session details",
)
async def get_session(
    session_id: str,
    user_id: str = Depends(get_current_user_id),
):
    return await chat_session_service.get_chat_session(
        user_id=user_id,
        session_id=session_id,
    )


@router.get(
    "/{session_id}/messages",
    response_model=ChatMessageListResponse,
    summary="Retrieve messages for a chat session",
)
async def get_session_messages(
    session_id: str,
    limit: int = Query(default=50, ge=1, le=200),
    offset: int = Query(default=0, ge=0),
    user_id: str = Depends(get_current_user_id),
):
    return await chat_service.get_session_messages(
        user_id=user_id,
        session_id=session_id,
        limit=limit,
        offset=offset,
    )


@router.patch(
    "/{session_id}",
    response_model=ChatSessionResponse,
    summary="Rename a chat session",
)
async def rename_session(
    session_id: str,
    request: ChatSessionUpdateRequest,
    user_id: str = Depends(get_current_user_id),
):
    return await chat_session_service.rename_chat_session(
        user_id=user_id,
        session_id=session_id,
        request=request,
    )


@router.delete(
    "/{session_id}",
    status_code=204,
    summary="Delete a chat session and its messages",
)
async def delete_session(
    session_id: str,
    user_id: str = Depends(get_current_user_id),
):
    await chat_session_service.delete_chat_session(
        user_id=user_id,
        session_id=session_id,
    )
