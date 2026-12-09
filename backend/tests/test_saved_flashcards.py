"""Tests for saving (starring) flashcards - US-002 / ADR-0002.

AI disclosure: written with help from Claude (Anthropic).
"""

import uuid
from unittest.mock import patch

import pytest
from fastapi.testclient import TestClient

from app.db import SessionLocal
from app.main import app
from app.models.document import Document
from app.models.flashcard import Flashcard, FlashcardSource
from app.models.user import User
from app.services.flashcard_generation import FlashcardContent
from app.workers.tasks import generate_flashcards_task

client = TestClient(app)

TEST_PASSWORD = "TestPassword123!"


def _create_user_and_token() -> tuple[int, dict]:
    email = f"test-{uuid.uuid4().hex[:8]}@example.com"
    client.post("/auth/signup", json={"email": email, "password": TEST_PASSWORD})
    login = client.post("/auth/login", json={"email": email, "password": TEST_PASSWORD})
    headers = {"Authorization": f"Bearer {login.json()['access_token']}"}

    db = SessionLocal()
    user_id = db.query(User).filter(User.email == email).first().id
    db.close()
    return user_id, headers


def _make_document(user_id: int) -> int:
    db = SessionLocal()
    document = Document(
        user_id=user_id,
        filename="test.pdf",
        storage_path=f"{uuid.uuid4().hex}.pdf",
        status="extracted",
        extracted_text="Photosynthesis turns light into chemical energy.",
    )
    db.add(document)
    db.commit()
    document_id = document.id
    db.close()
    return document_id


def _make_flashcard(document_id: int, front: str, saved: bool = False) -> int:
    db = SessionLocal()
    flashcard = Flashcard(
        document_id=document_id,
        front=front,
        back="answer",
        source=FlashcardSource.AI_GENERATED,
        saved=saved,
    )
    db.add(flashcard)
    db.commit()
    flashcard_id = flashcard.id
    db.close()
    return flashcard_id


def _delete_user(user_id: int) -> None:
    db = SessionLocal()
    doc_ids = [d.id for d in db.query(Document).filter(Document.user_id == user_id)]
    if doc_ids:
        db.query(Flashcard).filter(Flashcard.document_id.in_(doc_ids)).delete(
            synchronize_session=False
        )
        db.query(Document).filter(Document.id.in_(doc_ids)).delete(
            synchronize_session=False
        )
    db.query(User).filter(User.id == user_id).delete()
    db.commit()
    db.close()


@pytest.fixture
def user():
    user_id, headers = _create_user_and_token()
    yield user_id, headers
    _delete_user(user_id)


def test_new_flashcards_are_not_saved(user):
    user_id, headers = user
    document_id = _make_document(user_id)
    _make_flashcard(document_id, "Q1")

    response = client.get(f"/documents/{document_id}/flashcards", headers=headers)

    assert response.status_code == 200
    assert response.json()[0]["saved"] is False


def test_save_and_unsave_a_flashcard(user):
    user_id, headers = user
    flashcard_id = _make_flashcard(_make_document(user_id), "Q1")

    saved = client.put(f"/flashcards/{flashcard_id}/save", headers=headers)
    assert saved.status_code == 200
    assert saved.json()["saved"] is True

    # Saving twice is harmless.
    again = client.put(f"/flashcards/{flashcard_id}/save", headers=headers)
    assert again.json()["saved"] is True

    unsaved = client.delete(f"/flashcards/{flashcard_id}/save", headers=headers)
    assert unsaved.status_code == 200
    assert unsaved.json()["saved"] is False


def test_saved_list_only_has_my_saved_cards_from_every_document(user):
    user_id, headers = user
    first_doc = _make_document(user_id)
    second_doc = _make_document(user_id)
    keep_1 = _make_flashcard(first_doc, "keep 1", saved=True)
    keep_2 = _make_flashcard(second_doc, "keep 2", saved=True)
    _make_flashcard(first_doc, "not saved")

    other_id, _ = _create_user_and_token()
    try:
        _make_flashcard(_make_document(other_id), "someone else's", saved=True)

        response = client.get("/flashcards/saved", headers=headers)

        assert response.status_code == 200
        assert {card["id"] for card in response.json()} == {keep_1, keep_2}
    finally:
        _delete_user(other_id)


def test_cannot_save_another_users_flashcard(user):
    _, headers = user
    other_id, _ = _create_user_and_token()
    try:
        flashcard_id = _make_flashcard(_make_document(other_id), "not yours")

        assert client.put(f"/flashcards/{flashcard_id}/save", headers=headers).status_code == 404
        assert client.delete(f"/flashcards/{flashcard_id}/save", headers=headers).status_code == 404
    finally:
        _delete_user(other_id)


def test_save_requires_login(user):
    user_id, _ = user
    flashcard_id = _make_flashcard(_make_document(user_id), "Q1")

    assert client.put(f"/flashcards/{flashcard_id}/save").status_code == 401
    assert client.get("/flashcards/saved").status_code == 401


def test_regenerating_keeps_saved_ai_cards(user):
    user_id, _ = user
    document_id = _make_document(user_id)
    saved_id = _make_flashcard(document_id, "saved AI card", saved=True)
    _make_flashcard(document_id, "unsaved AI card")

    with patch("app.workers.tasks.generate_flashcards") as mock_generate:
        mock_generate.return_value = [FlashcardContent(front="new", back="card")]
        generate_flashcards_task(document_id)

    db = SessionLocal()
    fronts = {
        card.front
        for card in db.query(Flashcard).filter(Flashcard.document_id == document_id)
    }
    still_saved = db.get(Flashcard, saved_id).saved
    db.close()

    assert fronts == {"saved AI card", "new"}
    assert still_saved is True
