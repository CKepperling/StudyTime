from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field, field_validator

from app.schemas.flashcard import FlashcardOut


class FlashcardSetCreate(BaseModel):
    """Body for creating a set - just its name."""

    name: str = Field(min_length=1, max_length=100)

    @field_validator("name")
    @classmethod
    def name_not_blank(cls, value: str) -> str:
        value = value.strip()
        if not value:
            raise ValueError("Set name can't be blank")
        return value


class FlashcardSetSummary(BaseModel):
    """A set in the list view: name and how many cards it holds."""

    id: int
    name: str
    created_at: datetime
    card_count: int


class FlashcardSetOut(BaseModel):
    """One set with all of its cards."""

    id: int
    name: str
    created_at: datetime
    flashcards: list[FlashcardOut]

    model_config = ConfigDict(from_attributes=True)


class FlashcardSetAddCard(BaseModel):
    """Body for adding an existing flashcard to a set."""

    flashcard_id: int
