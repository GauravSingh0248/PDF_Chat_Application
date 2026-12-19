from app.rag.context_manager import (
    estimate_tokens,
    format_history_for_prompt,
    select_conversation_context,
)
from app.services.chat_session_service import generate_title_from_question


def test_estimate_tokens_nonzero_for_text():
    assert estimate_tokens("abcd") == 1
    assert estimate_tokens("abcdefgh") == 2


def test_select_conversation_context_respects_max_turns():
    messages = []
    for index in range(6):
        messages.append({"role": "user", "content": f"question {index}"})
        messages.append({"role": "assistant", "content": f"answer {index}"})

    selected = select_conversation_context(messages, max_turns=2, token_budget=5000)
    assert len(selected) == 4
    assert selected[0]["content"] == "question 4"
    assert selected[-1]["content"] == "answer 5"


def test_select_conversation_context_skips_empty_assistant():
    messages = [
        {"role": "user", "content": "What is ACID?"},
        {"role": "assistant", "content": ""},
        {"role": "user", "content": "Explain it"},
        {"role": "assistant", "content": "Atomicity, Consistency, Isolation, Durability"},
    ]
    selected = select_conversation_context(messages, max_turns=5, token_budget=5000)
    assert all(item["content"] for item in selected)
    assert selected[-1]["role"] == "assistant"


def test_token_budget_trims_oldest():
    messages = [
        {"role": "user", "content": "a" * 400},
        {"role": "assistant", "content": "b" * 400},
        {"role": "user", "content": "c" * 40},
        {"role": "assistant", "content": "d" * 40},
    ]
    selected = select_conversation_context(messages, max_turns=5, token_budget=50)
    assert selected
    joined = "".join(item["content"] for item in selected)
    assert "a" * 50 not in joined


def test_format_history_empty():
    assert "no prior" in format_history_for_prompt([])


def test_generate_title_from_question():
    assert generate_title_from_question("What is normalization?") == "What is normalization?"
    long_title = generate_title_from_question("A" * 100)
    assert len(long_title) <= 60
    assert long_title.endswith("…")
