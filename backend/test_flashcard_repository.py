
from app.database.flashcard_repository import (
    create_flashcard,
    get_flashcards_by_document,
    get_flashcard_by_id,
    delete_flashcard,
)

# Replace this with a real document_id from your documents table.
DOCUMENT_ID = "5c6a191d-0597-47e8-b693-5c0e956f2c91"

card = create_flashcard(
    document_id=DOCUMENT_ID,
    front="What is machine learning?",
    back="Machine learning enables systems to learn patterns from data.",
    source_question="Explain machine learning.",
    source_pages=[1, 2],
)

print("Created or retrieved card:", card)

cards = get_flashcards_by_document(DOCUMENT_ID)
print("Cards for document:", cards)

saved_card = get_flashcard_by_id(card["flashcard_id"])
print("Card by ID:", saved_card)

# Uncomment only when you want to remove this test card.
# print(delete_flashcard(card["flashcard_id"], DOCUMENT_ID))
