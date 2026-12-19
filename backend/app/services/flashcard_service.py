
from langchain_groq import ChatGroq

from app.rag.flashcard_prompt import FLASHCARD_PROMPT
from app.schemas.flashcards import FlashcardDecision
from app.database.flashcard_repository import create_flashcard


def generate_flashcard_from_chat(
    document_id: str,
    question: str,
    answer: str,
    context: str,
    source_pages: list[int] | None = None,
) -> dict | None:
    """
    Evaluate a chat interaction and save a flashcard if appropriate.

    Returns:
        dict: The saved flashcard or existing duplicate.
        None: If the interaction is unsuitable for a flashcard.
    """

    # Skip empty or insufficient input.
    if (
        not question.strip()
        or not answer.strip()
        or not context.strip()
    ):
        return None

    # Initialize the LLM.
    llm = ChatGroq(
        model="openai/gpt-oss-20b",
        temperature=0,
    )

    # Require output matching the Pydantic schema.
    structured_llm = llm.with_structured_output(
        FlashcardDecision
    )

    # Connect the prompt to the structured LLM.
    flashcard_chain = FLASHCARD_PROMPT | structured_llm

    # Evaluate the interaction.
    decision = flashcard_chain.invoke(
        {
            "question": question,
            "answer": answer,
            "context": context,
        }
    )

    # Skip interactions that don't contain useful learning content.
    if not decision.should_create:
        return None

    front = decision.front.strip()
    back = decision.back.strip()

    # Validate the generated card before saving.
    if not front or not back:
        return None

    # Save the flashcard using the existing repository.
    return create_flashcard(
        document_id=document_id,
        front=front,
        back=back,
        source_question=question,
        source_pages=source_pages or [],
    )
