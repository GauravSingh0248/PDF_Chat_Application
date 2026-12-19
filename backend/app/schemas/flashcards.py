
from pydantic import BaseModel, Field


class FlashcardDecision(BaseModel):
    """Determines whether a chat interaction should create a flashcard."""

    should_create: bool = Field(
        description=(
            "True only when the interaction contains a useful "
            "educational concept worth revising."
        )
    )

    front: str = Field(
        default="",
        description="A concise, standalone flashcard question."
    )

    back: str = Field(
        default="",
        description="A concise answer grounded in the PDF context."
    )
