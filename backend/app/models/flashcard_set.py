from datetime import datetime
from typing import TYPE_CHECKING

from sqlalchemy import Column, ForeignKey, String, Table
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db import Base

if TYPE_CHECKING:
    from app.models.flashcard import Flashcard


# US-003 / ADR-0003: which flashcards are in which set. A card can be in
# several sets, and a set can hold cards from several documents.
# ondelete="CASCADE" removes a card's memberships at the database level
# when the card (or set) is deleted, including bulk deletes that skip
# the ORM.
flashcard_set_items = Table(
    "flashcard_set_items",
    Base.metadata,
    Column(
        "set_id",
        ForeignKey("flashcard_sets.id", ondelete="CASCADE"),
        primary_key=True,
    ),
    Column(
        "flashcard_id",
        ForeignKey("flashcards.id", ondelete="CASCADE"),
        primary_key=True,
    ),
)


class FlashcardSet(Base):
    """A named set of flashcards a user saved, e.g. "Biology exam 1"."""

    __tablename__ = "flashcard_sets"

    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id"))
    name: Mapped[str] = mapped_column(String(100))
    created_at: Mapped[datetime] = mapped_column(default=datetime.utcnow)

    flashcards: Mapped[list["Flashcard"]] = relationship(
        secondary=flashcard_set_items, order_by="Flashcard.created_at"
    )
