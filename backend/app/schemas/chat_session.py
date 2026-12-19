from datetime import datetime
from typing import List, Optional

from pydantic import BaseModel, Field


class ChatSessionCreateRequest(BaseModel):
    document_id: str = Field(
        ...,
        min_length=1,
        description="Processed document this chat session belongs to",
    )
    title: Optional[str] = Field(
        default=None,
        max_length=120,
        description="Optional initial title; otherwise set from the first question",
    )


class ChatSessionUpdateRequest(BaseModel):
    title: str = Field(
        ...,
        min_length=1,
        max_length=120,
        description="New conversation title",
    )


class ChatSessionResponse(BaseModel):
    session_id: str
    user_id: str
    document_id: str
    title: str
    summary: Optional[str] = None
    document_available: bool = True
    created_at: datetime
    updated_at: datetime


class ChatSessionListResponse(BaseModel):
    sessions: List[ChatSessionResponse]
    total: int
    limit: int
    offset: int
