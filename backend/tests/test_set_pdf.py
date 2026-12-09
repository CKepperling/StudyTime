"""Tests for downloading a flashcard set as a PDF - US-005 / ADR-0005.

AI disclosure: written with help from Claude (Anthropic), then reviewed
and run by Ryan Cochling. Covers acceptance criteria 2 and 4 to 7;
criteria 1 and 3 are also checked by hand in the browser.
"""

from io import BytesIO

import pytest
from fastapi.testclient import TestClient
from pypdf import PdfReader

from app.db import SessionLocal
from app.main import app
from app.models.flashcard import Flashcard
from app.services.set_pdf import set_pdf_filename
from tests.test_flashcard_sets import (
    _create_set,
    _create_user,
    _delete_user,
    _make_document,
    _make_flashcard,
)

client = TestClient(app)


@pytest.fixture
def owner():
    user_id, headers = _create_user()
    yield user_id, headers
    _delete_user(user_id)


@pytest.fixture
def stranger():
    user_id, headers = _create_user()
    yield user_id, headers
    _delete_user(user_id)


def _pdf_text(pdf_bytes: bytes) -> str:
    reader = PdfReader(BytesIO(pdf_bytes))
    return "\n".join(page.extract_text() for page in reader.pages)


def _add_card(set_id: int, headers: dict, flashcard_id: int) -> None:
    response = client.post(
        f"/flashcard-sets/{set_id}/cards",
        json={"flashcard_id": flashcard_id},
        headers=headers,
    )
    assert response.status_code == 200


def _set_back(flashcard_id: int, back: str) -> None:
    db = SessionLocal()
    db.get(Flashcard, flashcard_id).back = back
    db.commit()
    db.close()


def test_pdf_has_title_and_every_card(owner):
    # Criteria 2 and 4: set name as title, every card's front and back,
    # and a filename based on the set's name.
    user_id, headers = owner
    set_id = _create_set(headers, "Biology Exam 1")
    document_id = _make_document(user_id)
    card_1 = _make_flashcard(document_id, "What is photosynthesis?")
    _set_back(card_1, "Turning light into chemical energy")
    card_2 = _make_flashcard(document_id, "Where does it happen?")
    _set_back(card_2, "In the chloroplasts")
    _add_card(set_id, headers, card_1)
    _add_card(set_id, headers, card_2)

    response = client.get(f"/flashcard-sets/{set_id}/pdf", headers=headers)

    assert response.status_code == 200
    assert response.headers["content-type"] == "application/pdf"
    assert (
        response.headers["content-disposition"]
        == 'attachment; filename="biology-exam-1.pdf"'
    )
    text = _pdf_text(response.content)
    assert "Biology Exam 1" in text
    assert "2 cards" in text
    assert "What is photosynthesis?" in text
    assert "Turning light into chemical energy" in text
    assert "Where does it happen?" in text
    assert "In the chloroplasts" in text


def test_pdf_shows_accents_symbols_and_long_text(owner):
    # Criterion 3: special characters come through, and long text wraps
    # onto more lines instead of being cut off.
    user_id, headers = owner
    set_id = _create_set(headers, "Café & “Quotes”")
    card = _make_flashcard(_make_document(user_id), "Qu'est-ce que l'énergie? Δx ≤ π")
    long_answer = " ".join(["mitochondria"] * 80)
    _set_back(card, long_answer)
    _add_card(set_id, headers, card)

    response = client.get(f"/flashcard-sets/{set_id}/pdf", headers=headers)

    assert response.status_code == 200
    text = _pdf_text(response.content)
    assert "Café & “Quotes”" in text
    assert "Qu'est-ce que l'énergie? Δx ≤ π" in text
    assert text.count("mitochondria") == 80
    assert response.headers["content-disposition"] == 'attachment; filename="cafe-quotes.pdf"'


def test_pdf_for_one_card_says_one_card(owner):
    user_id, headers = owner
    set_id = _create_set(headers, "Solo")
    _add_card(set_id, headers, _make_flashcard(_make_document(user_id), "Only question"))

    response = client.get(f"/flashcard-sets/{set_id}/pdf", headers=headers)

    assert "1 card" in _pdf_text(response.content)


def test_empty_set_still_downloads(owner):
    # Criterion 5.
    _, headers = owner
    set_id = _create_set(headers, "Nothing yet")

    response = client.get(f"/flashcard-sets/{set_id}/pdf", headers=headers)

    assert response.status_code == 200
    assert response.headers["content-type"] == "application/pdf"
    text = _pdf_text(response.content)
    assert "Nothing yet" in text
    assert "This set is empty." in text


def test_other_users_set_is_404(owner, stranger):
    # Criterion 6.
    _, owner_headers = owner
    _, stranger_headers = stranger
    set_id = _create_set(owner_headers)

    response = client.get(f"/flashcard-sets/{set_id}/pdf", headers=stranger_headers)

    assert response.status_code == 404


def test_missing_set_is_404(owner):
    _, headers = owner

    response = client.get("/flashcard-sets/999999999/pdf", headers=headers)

    assert response.status_code == 404


def test_not_logged_in_is_401():
    # Criterion 7.
    response = client.get("/flashcard-sets/1/pdf")

    assert response.status_code == 401


@pytest.mark.parametrize(
    ("name", "expected"),
    [
        ("Biology Exam 1", "biology-exam-1.pdf"),
        ("  CS 3704: Final!! ", "cs-3704-final.pdf"),
        ("../../etc/passwd", "etc-passwd.pdf"),
        ("“”!!", "flashcard-set.pdf"),
    ],
)
def test_filename_is_safe(name, expected):
    assert set_pdf_filename(name) == expected
