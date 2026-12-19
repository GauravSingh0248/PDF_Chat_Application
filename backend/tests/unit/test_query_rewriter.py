from app.rag.query_rewriter import needs_rewrite, rewrite_question


def test_needs_rewrite_false_without_history():
    assert needs_rewrite("Explain its types.", []) is False


def test_needs_rewrite_true_for_follow_up():
    history = [
        {"role": "user", "content": "What is normalization?"},
        {"role": "assistant", "content": "Normalization reduces redundancy."},
    ]
    assert needs_rewrite("Explain its types.", history) is True


def test_rewrite_falls_back_without_history():
    assert rewrite_question("What is a primary key?", []) == "What is a primary key?"
