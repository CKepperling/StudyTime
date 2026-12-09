"""Saveable flashcard sets - US-003 / ADR-0003.

A user creates named sets and adds flashcards to them from any of their
documents. Deleting and downloading a whole set are US-004 and US-005.
"""

from fastapi import APIRouter, Depends, HTTPException, Response, status
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.api.deps import get_current_user
from app.db import get_db
from app.models.document import Document
from app.models.flashcard import Flashcard
from app.models.flashcard_set import FlashcardSet, flashcard_set_items
from app.models.user import User
from app.schemas.flashcard_set import (
    FlashcardSetAddCard,
    FlashcardSetCreate,
    FlashcardSetOut,
    FlashcardSetSummary,
)

router = APIRouter(prefix="/flashcard-sets", tags=["flashcard sets"])


def _get_owned_set(set_id: int, current_user: User, db: Session) -> FlashcardSet:
    flashcard_set = db.get(FlashcardSet, set_id)
    if flashcard_set is None or flashcard_set.user_id != current_user.id:
        # Same 404 for "doesn't exist" and "not yours", like flashcards.py.
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Flashcard set not found"
        )
    return flashcard_set


@router.post("", response_model=FlashcardSetOut, status_code=status.HTTP_201_CREATED)
def create_set(
    set_in: FlashcardSetCreate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    flashcard_set = FlashcardSet(user_id=current_user.id, name=set_in.name)
    db.add(flashcard_set)
    db.commit()
    db.refresh(flashcard_set)
    return flashcard_set


@router.get("", response_model=list[FlashcardSetSummary])
def list_sets(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """The current user's sets, newest first, with a card count each."""
    rows = db.execute(
        select(FlashcardSet, func.count(flashcard_set_items.c.flashcard_id))
        .outerjoin(flashcard_set_items, flashcard_set_items.c.set_id == FlashcardSet.id)
        .where(FlashcardSet.user_id == current_user.id)
        .group_by(FlashcardSet.id)
        .order_by(FlashcardSet.created_at.desc(), FlashcardSet.id.desc())
    ).all()
    return [
        FlashcardSetSummary(
            id=s.id, name=s.name, created_at=s.created_at, card_count=count
        )
        for s, count in rows
    ]


@router.get("/{set_id}", response_model=FlashcardSetOut)
def get_set(
    set_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    return _get_owned_set(set_id, current_user, db)


@router.post("/{set_id}/cards", response_model=FlashcardSetOut)
def add_card_to_set(
    set_id: int,
    body: FlashcardSetAddCard,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Add one of the user's flashcards to one of their sets. Adding a
    card that's already in the set does nothing, so a double click
    can't add it twice.
    """
    flashcard_set = _get_owned_set(set_id, current_user, db)
    flashcard = db.execute(
        select(Flashcard)
        .join(Document, Flashcard.document_id == Document.id)
        .where(Flashcard.id == body.flashcard_id, Document.user_id == current_user.id)
    ).scalar_one_or_none()
    if flashcard is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Flashcard not found"
        )

    if flashcard not in flashcard_set.flashcards:
        flashcard_set.flashcards.append(flashcard)
        db.commit()
        db.refresh(flashcard_set)
    return flashcard_set


@router.delete("/{set_id}/cards/{flashcard_id}", status_code=status.HTTP_204_NO_CONTENT)
def remove_card_from_set(
    set_id: int,
    flashcard_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Take a card out of a set. The card itself is not deleted."""
    flashcard_set = _get_owned_set(set_id, current_user, db)
    card = next((c for c in flashcard_set.flashcards if c.id == flashcard_id), None)
    if card is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Flashcard not in this set"
        )
    flashcard_set.flashcards.remove(card)
    db.commit()
    return Response(status_code=status.HTTP_204_NO_CONTENT)
