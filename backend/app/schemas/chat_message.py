from datetime import datetime
from typing import Any, Dict, List, Literal, Optional

from pydantic import BaseModel, Field

from app.schemas.chat import Source


class ChatMessageResponse(BaseModel):
    message_id: str
    session_id: str
    role: Literal["user", "assistant"]
    content: str
    sources: List[Source] = Field(default_factory=list)
    metadata: Optional[Dict[str, Any]] = None
    request_id: Optional[str] = None
    created_at: datetime


class ChatMessageListResponse(BaseModel):
    messages: List[ChatMessageResponse]
    total: int
    limit: int
    offset: int
