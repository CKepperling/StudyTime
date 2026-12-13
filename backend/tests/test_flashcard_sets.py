"""Tests for saveable flashcard sets - US-003 / ADR-0003.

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
from app.models.flashcard_set import FlashcardSet
from app.models.user import User
from app.services.flashcard_generation import FlashcardContent
from app.workers.tasks import generate_flashcards_task

client = TestClient(app)

TEST_PASSWORD = "TestPassword123!"


def _create_user() -> tuple[int, dict]:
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


def _make_flashcard(document_id: int, front: str) -> int:
    db = SessionLocal()
    flashcard = Flashcard(
        document_id=document_id,
        front=front,
        back="answer",
        source=FlashcardSource.AI_GENERATED,
    )
    db.add(flashcard)
    db.commit()
    flashcard_id = flashcard.id
    db.close()
    return flashcard_id


def _delete_user(user_id: int) -> None:
    db = SessionLocal()
    db.query(FlashcardSet).filter(FlashcardSet.user_id == user_id).delete()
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
    user_id, headers = _create_user()
    yield user_id, headers
    _delete_user(user_id)


@pytest.fixture
def other_user():
    user_id, headers = _create_user()
    yield user_id, headers
    _delete_user(user_id)


def _create_set(headers: dict, name: str = "Biology exam 1") -> int:
    response = client.post("/flashcard-sets", json={"name": name}, headers=headers)
    assert response.status_code == 201
    return response.json()["id"]


def test_create_set(user):
    _, headers = user

    response = client.post("/flashcard-sets", json={"name": "  Biology exam 1 "}, headers=headers)

    assert response.status_code == 201
    body = response.json()
    assert body["name"] == "Biology exam 1"
    assert body["flashcards"] == []


@pytest.mark.parametrize("name", ["", "   ", "x" * 101])
def test_create_set_rejects_bad_names(user, name):
    _, headers = user

    response = client.post("/flashcard-sets", json={"name": name}, headers=headers)

    assert response.status_code == 422


def test_add_cards_from_different_documents(user):
    user_id, headers = user
    set_id = _create_set(headers)
    card_1 = _make_flashcard(_make_document(user_id), "Q1")
    card_2 = _make_flashcard(_make_document(user_id), "Q2")

    client.post(f"/flashcard-sets/{set_id}/cards", json={"flashcard_id": card_1}, headers=headers)
    response = client.post(
        f"/flashcard-sets/{set_id}/cards", json={"flashcard_id": card_2}, headers=headers
    )

    assert response.status_code == 200
    assert [card["id"] for card in response.json()["flashcards"]] == [card_1, card_2]


def test_adding_the_same_card_twice_keeps_one_copy(user):
    user_id, headers = user
    set_id = _create_set(headers)
    card = _make_flashcard(_make_document(user_id), "Q1")

    for _ in range(2):
        response = client.post(
            f"/flashcard-sets/{set_id}/cards", json={"flashcard_id": card}, headers=headers
        )

    assert len(response.json()["flashcards"]) == 1


def test_list_sets_shows_card_counts_newest_first(user):
    user_id, headers = user
    older = _create_set(headers, "Older")
    newer = _create_set(headers, "Newer")
    card = _make_flashcard(_make_document(user_id), "Q1")
    client.post(f"/flashcard-sets/{older}/cards", json={"flashcard_id": card}, headers=headers)

    response = client.get("/flashcard-sets", headers=headers)

    assert response.status_code == 200
    assert [(s["id"], s["card_count"]) for s in response.json()] == [(newer, 0), (older, 1)]


def test_remove_card_keeps_the_card(user):
    user_id, headers = user
    set_id = _create_set(headers)
    card = _make_flashcard(_make_document(user_id), "Q1")
    client.post(f"/flashcard-sets/{set_id}/cards", json={"flashcard_id": card}, headers=headers)

    response = client.delete(f"/flashcard-sets/{set_id}/cards/{card}", headers=headers)

    assert response.status_code == 204
    assert client.get(f"/flashcard-sets/{set_id}", headers=headers).json()["flashcards"] == []
    db = SessionLocal()
    assert db.get(Flashcard, card) is not None
    db.close()


def test_removing_a_card_not_in_the_set_is_404(user):
    user_id, headers = user
    set_id = _create_set(headers)
    card = _make_flashcard(_make_document(user_id), "Q1")

    response = client.delete(f"/flashcard-sets/{set_id}/cards/{card}", headers=headers)

    assert response.status_code == 404


def test_other_users_cannot_see_or_change_my_set(user, other_user):
    user_id, headers = user
    _, other_headers = other_user
    set_id = _create_set(headers)
    card = _make_flashcard(_make_document(user_id), "Q1")

    assert client.get("/flashcard-sets", headers=other_headers).json() == []
    assert client.get(f"/flashcard-sets/{set_id}", headers=other_headers).status_code == 404
    assert (
        client.post(
            f"/flashcard-sets/{set_id}/cards", json={"flashcard_id": card}, headers=other_headers
        ).status_code
        == 404
    )


def test_cannot_add_another_users_card(user, other_user):
    _, headers = user
    other_id, _ = other_user
    set_id = _create_set(headers)
    their_card = _make_flashcard(_make_document(other_id), "not yours")

    response = client.post(
        f"/flashcard-sets/{set_id}/cards", json={"flashcard_id": their_card}, headers=headers
    )

    assert response.status_code == 404


def test_sets_require_login():
    assert client.get("/flashcard-sets").status_code == 401
    assert client.post("/flashcard-sets", json={"name": "x"}).status_code == 401


def test_regenerating_keeps_ai_cards_that_are_in_a_set(user):
    user_id, headers = user
    document_id = _make_document(user_id)
    kept = _make_flashcard(document_id, "in a set")
    _make_flashcard(document_id, "not in a set")
    set_id = _create_set(headers)
    client.post(f"/flashcard-sets/{set_id}/cards", json={"flashcard_id": kept}, headers=headers)

    with patch("app.workers.tasks.generate_flashcards") as mock_generate:
        mock_generate.return_value = [FlashcardContent(front="new", back="card")]
        generate_flashcards_task(document_id)

    db = SessionLocal()
    fronts = {c.front for c in db.query(Flashcard).filter(Flashcard.document_id == document_id)}
    db.close()
    assert fronts == {"in a set", "new"}
    assert len(client.get(f"/flashcard-sets/{set_id}", headers=headers).json()["flashcards"]) == 1


def test_deleting_a_document_removes_its_cards_from_sets(user):
    user_id, headers = user
    document_id = _make_document(user_id)
    card = _make_flashcard(document_id, "Q1")
    set_id = _create_set(headers)
    client.post(f"/flashcard-sets/{set_id}/cards", json={"flashcard_id": card}, headers=headers)

    assert client.delete(f"/documents/{document_id}", headers=headers).status_code == 204

    body = client.get(f"/flashcard-sets/{set_id}", headers=headers).json()
    assert body["flashcards"] == []

def test_delete_set_removes_set_and_keeps_cards(user):
    user_id, headers = user
    set_id = _create_set(headers)
    card = _make_flashcard(_make_document(user_id), "Q1")
    client.post(f"/flashcard-sets/{set_id}/cards", json={"flashcard_id": card}, headers=headers)

    response = client.delete(f"/flashcard-sets/{set_id}", headers=headers)

    assert response.status_code == 204
    assert client.get(f"/flashcard-sets/{set_id}", headers=headers).status_code == 404
    assert all(s["id"] != set_id for s in client.get("/flashcard-sets", headers=headers).json())

    db = SessionLocal()
    assert db.get(FlashcardSet, set_id) is None
    assert db.get(Flashcard, card) is not None
    db.close()


def test_delete_nonexistent_set_is_404(user):
    _, headers = user

    response = client.delete("/flashcard-sets/999999", headers=headers)

    assert response.status_code == 404


def test_other_user_cannot_delete_my_set(user, other_user):
    user_id, headers = user
    _, other_headers = other_user
    set_id = _create_set(headers)
    card = _make_flashcard(_make_document(user_id), "Q1")
    client.post(f"/flashcard-sets/{set_id}/cards", json={"flashcard_id": card}, headers=headers)

    response = client.delete(f"/flashcard-sets/{set_id}", headers=other_headers)

    assert response.status_code == 404
    assert client.get(f"/flashcard-sets/{set_id}", headers=headers).status_code == 200


def test_delete_set_requires_login(user):
    _, headers = user
    set_id = _create_set(headers)

    response = client.delete(f"/flashcard-sets/{set_id}")

    assert response.status_code == 401