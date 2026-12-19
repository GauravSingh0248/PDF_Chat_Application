from typing import List, Optional

from pydantic import BaseModel, Field


class ChatRequest(BaseModel):
    session_id: str = Field(
        ...,
        min_length=1,
        description="Chat session identifier",
        examples=["a7c91e25-5b3a-4c91-9f21-123456789abc"],
    )
    question: str = Field(
        ...,
        title="User Question",
        min_length=1,
        max_length=2000,
        description="Question asked by the user",
        examples=["Give the Summary of the pdf"],
    )
    request_id: str = Field(
        ...,
        min_length=1,
        max_length=120,
        description="Client-generated idempotency key for safe retries",
    )


class Source(BaseModel):
    document: str
    page: int = Field(..., ge=1)


class ChatResponse(BaseModel):
    answer: str
    sources: List[Source]
    session_id: str
    message_id: str
    request_id: str
    rewritten_question: Optional[str] = None
