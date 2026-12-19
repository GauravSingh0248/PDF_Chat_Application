from app.schemas.chat import ChatRequest, ChatResponse


def test_chat_request_requires_session_and_request_id():
    payload = ChatRequest(
        session_id="session-1",
        question="What is ACID?",
        request_id="req-1",
    )
    assert payload.session_id == "session-1"
    assert payload.request_id == "req-1"


def test_chat_response_includes_session_fields():
    response = ChatResponse(
        answer="Atomicity, Consistency, Isolation, Durability",
        sources=[],
        session_id="session-1",
        message_id="msg-1",
        request_id="req-1",
    )
    assert response.message_id == "msg-1"
