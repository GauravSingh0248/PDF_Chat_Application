from fastapi import APIRouter, Depends

from app.core.dependencies import get_current_user_id
from app.schemas.chat import ChatRequest, ChatResponse
from app.services.chat_service import send_chat_message


router = APIRouter(
    prefix="/api/chat",
    tags=["Chat"],
)


@router.post(
    "",
    response_model=ChatResponse,
    summary="Send a message in an existing chat session",
)
async def chat(
    request: ChatRequest,
    user_id: str = Depends(get_current_user_id),
):
    return await send_chat_message(user_id=user_id, request=request)
