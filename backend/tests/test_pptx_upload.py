"""Tests for PowerPoint (.pptx) upload and text extraction - US-001 / ADR-0001.

Sample decks are built in memory with python-pptx itself rather than
checked in as binary fixtures, so each test shows exactly what's on
every slide it uploads.
"""

import uuid
from io import BytesIO
from unittest.mock import patch

import pytest
from fastapi.testclient import TestClient
from fpdf import FPDF
from PIL import Image
from pptx import Presentation
from pptx.util import Inches

from app.api.documents import MAX_UPLOAD_BYTES
from app.db import SessionLocal
from app.main import app
from app.models.document import Document
from app.models.summary import Summary
from app.models.user import User
from app.services.extraction import (
    ExtractionError,
    extract_pdf_text,
    extract_pptx_text,
    extract_text,
)
from app.services.summary import SummaryContent
from app.storage import UPLOAD_DIR
from app.workers.tasks import extract_document_text

client = TestClient(app)

TEST_PASSWORD = "TestPassword123!"
PPTX_TYPE = "application/vnd.openxmlformats-officedocument.presentationml.presentation"


def unique_email() -> str:
    return f"test-{uuid.uuid4().hex[:8]}@example.com"


def _save(presentation) -> bytes:
    buffer = BytesIO()
    presentation.save(buffer)
    return buffer.getvalue()


def make_pptx_with_text() -> bytes:
    """Three slides: a title slide with notes, a bullet slide, and a
    slide holding only a table - one of each place text can live.
    """
    prs = Presentation()

    slide = prs.slides.add_slide(prs.slide_layouts[0])
    slide.shapes.title.text = "Cell Biology"
    slide.placeholders[1].text = "Lecture 1"
    slide.notes_slide.notes_text_frame.text = "Remind students about the quiz"

    slide = prs.slides.add_slide(prs.slide_layouts[1])
    slide.shapes.title.text = "Mitochondria"
    slide.placeholders[1].text = "Powerhouse of the cell"

    slide = prs.slides.add_slide(prs.slide_layouts[6])  # blank layout
    table = slide.shapes.add_table(1, 2, Inches(1), Inches(1), Inches(4), Inches(1)).table
    table.cell(0, 0).text = "Ribosome"
    table.cell(0, 1).text = "Makes proteins"

    return _save(prs)


def make_pptx_images_only() -> bytes:
    image = BytesIO()
    Image.new("RGB", (10, 10), "red").save(image, format="PNG")
    image.seek(0)

    prs = Presentation()
    slide = prs.slides.add_slide(prs.slide_layouts[6])  # blank layout
    slide.shapes.add_picture(image, Inches(1), Inches(1))
    return _save(prs)


def make_pdf_with_text() -> bytes:
    pdf = FPDF()
    pdf.add_page()
    pdf.set_font("Helvetica", size=12)
    pdf.cell(text="Hello StudyTime")
    return bytes(pdf.output())


def _write(data: bytes, extension: str):
    path = UPLOAD_DIR / f"{uuid.uuid4().hex}{extension}"
    path.write_bytes(data)
    return path


@pytest.fixture
def user_and_headers():
    """A fresh user as (User row, auth headers), cleaned up afterwards
    along with any documents (and their summaries) they created.
    """
    email = unique_email()
    client.post("/auth/signup", json={"email": email, "password": TEST_PASSWORD})
    login = client.post("/auth/login", json={"email": email, "password": TEST_PASSWORD})
    headers = {"Authorization": f"Bearer {login.json()['access_token']}"}

    db = SessionLocal()
    user = db.query(User).filter(User.email == email).first()
    db.expunge(user)
    db.close()

    yield user, headers

    db = SessionLocal()
    document_ids = [
        row[0] for row in db.query(Document.id).filter(Document.user_id == user.id).all()
    ]
    if document_ids:
        db.query(Summary).filter(Summary.document_id.in_(document_ids)).delete(
            synchronize_session=False
        )
    db.query(Document).filter(Document.user_id == user.id).delete()
    db.query(User).filter(User.id == user.id).delete()
    db.commit()
    db.close()


def _make_document(user, storage_path: str) -> int:
    db = SessionLocal()
    document = Document(
        user_id=user.id,
        filename="slides.pptx",
        storage_path=storage_path,
        status="pending",
    )
    db.add(document)
    db.commit()
    document_id = document.id
    db.close()
    return document_id


def _document(document_id: int) -> Document:
    db = SessionLocal()
    document = db.get(Document, document_id)
    db.expunge(document)
    db.close()
    return document


def _only_document(user) -> Document:
    db = SessionLocal()
    documents = db.query(Document).filter(Document.user_id == user.id).all()
    for document in documents:
        db.expunge(document)
    db.close()
    assert len(documents) == 1
    return documents[0]


# ============================================================
# app/services/extraction.py - unit tests
# ============================================================


def test_extract_pptx_text_reads_every_slide_in_order():
    text = extract_pptx_text(_write(make_pptx_with_text(), ".pptx"))

    expected_in_order = [
        "Cell Biology",
        "Lecture 1",
        "Remind students about the quiz",  # speaker notes
        "Mitochondria",
        "Powerhouse of the cell",
        "Ribosome",  # table cells
        "Makes proteins",
    ]
    positions = [text.index(piece) for piece in expected_in_order]
    assert positions == sorted(positions)


def test_extract_pptx_text_separates_slides():
    text = extract_pptx_text(_write(make_pptx_with_text(), ".pptx"))

    assert len(text.split("\n\n")) == 3


def test_extract_pptx_text_reads_text_inside_grouped_shapes():
    prs = Presentation()
    slide = prs.slides.add_slide(prs.slide_layouts[6])
    group = slide.shapes.add_group_shape()
    group.shapes.add_textbox(Inches(1), Inches(1), Inches(3), Inches(1)).text = "Grouped label"

    text = extract_pptx_text(_write(_save(prs), ".pptx"))

    assert text == "Grouped label"


def test_extract_pptx_text_images_only_returns_no_text():
    text = extract_pptx_text(_write(make_pptx_images_only(), ".pptx"))

    assert text.strip() == ""


def test_extract_pptx_text_rejects_a_renamed_pdf():
    with pytest.raises(ExtractionError):
        extract_pptx_text(_write(make_pdf_with_text(), ".pptx"))


def test_extract_pptx_text_rejects_a_missing_file():
    with pytest.raises(ExtractionError):
        extract_pptx_text(UPLOAD_DIR / "does-not-exist.pptx")


def test_extract_pdf_text_reads_text():
    text = extract_pdf_text(_write(make_pdf_with_text(), ".pdf"))

    assert "Hello StudyTime" in text


def test_extract_pdf_text_rejects_garbage():
    with pytest.raises(ExtractionError):
        extract_pdf_text(_write(b"not a pdf at all", ".pdf"))


def test_extract_text_picks_reader_by_extension():
    assert "Hello StudyTime" in extract_text(_write(make_pdf_with_text(), ".pdf"))
    assert "Mitochondria" in extract_text(_write(make_pptx_with_text(), ".pptx"))
    # Extension case shouldn't matter.
    assert "Mitochondria" in extract_text(_write(make_pptx_with_text(), ".PPTX"))


def test_extract_text_rejects_unsupported_extension():
    with pytest.raises(ExtractionError):
        extract_text(_write(b"old binary slides", ".ppt"))


# ============================================================
# extract_document_text worker with .pptx files
# ============================================================


def test_worker_extracts_pptx(user_and_headers):
    user, _ = user_and_headers
    path = _write(make_pptx_with_text(), ".pptx")
    document_id = _make_document(user, path.name)

    extract_document_text(document_id)

    document = _document(document_id)
    assert document.status == "extracted"
    assert "Mitochondria" in document.extracted_text
    assert "Remind students about the quiz" in document.extracted_text


def test_worker_marks_image_only_pptx_no_text_found(user_and_headers):
    user, _ = user_and_headers
    path = _write(make_pptx_images_only(), ".pptx")
    document_id = _make_document(user, path.name)

    extract_document_text(document_id)

    assert _document(document_id).status == "no_text_found"


@pytest.mark.parametrize(
    "data",
    [make_pdf_with_text(), b"PK\x03\x04 broken zip"],
    ids=["renamed-pdf", "broken-file"],
)
def test_worker_marks_fake_pptx_extraction_failed(user_and_headers, data):
    user, _ = user_and_headers
    path = _write(data, ".pptx")
    document_id = _make_document(user, path.name)

    extract_document_text(document_id)

    assert _document(document_id).status == "extraction_failed"


# ============================================================
# POST /documents - integration tests (upload runs extraction
# synchronously because CELERY_TASK_ALWAYS_EAGER is set)
# ============================================================


def test_upload_pptx_success(user_and_headers):
    user, headers = user_and_headers

    response = client.post(
        "/documents",
        files={"file": ("lecture-1.pptx", make_pptx_with_text(), PPTX_TYPE)},
        headers=headers,
    )

    assert response.status_code == 201
    assert response.json()["filename"] == "lecture-1.pptx"

    document = _only_document(user)
    assert document.storage_path.endswith(".pptx")
    assert (UPLOAD_DIR / document.storage_path).exists()
    assert document.status == "extracted"
    assert "Cell Biology" in document.extracted_text
    assert "Powerhouse of the cell" in document.extracted_text


def test_upload_image_only_pptx_is_no_text_found(user_and_headers):
    user, headers = user_and_headers

    response = client.post(
        "/documents",
        files={"file": ("pictures.pptx", make_pptx_images_only(), PPTX_TYPE)},
        headers=headers,
    )

    assert response.status_code == 201
    assert _only_document(user).status == "no_text_found"


def test_upload_renamed_pdf_as_pptx_is_extraction_failed(user_and_headers):
    user, headers = user_and_headers

    response = client.post(
        "/documents",
        files={"file": ("sneaky.pptx", make_pdf_with_text(), PPTX_TYPE)},
        headers=headers,
    )

    assert response.status_code == 201
    assert _only_document(user).status == "extraction_failed"


def test_upload_pdf_still_works(user_and_headers):
    user, headers = user_and_headers

    response = client.post(
        "/documents",
        files={"file": ("notes.pdf", make_pdf_with_text(), "application/pdf")},
        headers=headers,
    )

    assert response.status_code == 201
    document = _only_document(user)
    assert document.storage_path.endswith(".pdf")
    assert document.status == "extracted"
    assert "Hello StudyTime" in document.extracted_text


@pytest.mark.parametrize(
    ("filename", "content_type"),
    [
        ("old-slides.ppt", "application/vnd.ms-powerpoint"),
        (
            "essay.docx",
            "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
        ),
        ("diagram.png", "image/png"),
    ],
)
def test_upload_rejects_unsupported_formats(user_and_headers, filename, content_type):
    user, headers = user_and_headers

    response = client.post(
        "/documents",
        files={"file": (filename, b"some file contents", content_type)},
        headers=headers,
    )

    assert response.status_code == 400
    detail = response.json()["detail"]
    assert ".pdf" in detail
    assert ".pptx" in detail

    db = SessionLocal()
    assert db.query(Document).filter(Document.user_id == user.id).count() == 0
    db.close()


@pytest.mark.parametrize(
    ("filename", "content_type"),
    [
        ("slides.pptx", "application/pdf"),
        ("notes.pdf", PPTX_TYPE),
        ("slides.pptx", "application/octet-stream"),
    ],
)
def test_upload_rejects_extension_and_content_type_mismatch(
    user_and_headers, filename, content_type
):
    _, headers = user_and_headers

    response = client.post(
        "/documents",
        files={"file": (filename, make_pptx_with_text(), content_type)},
        headers=headers,
    )

    assert response.status_code == 400


def test_upload_rejects_empty_pptx(user_and_headers):
    _, headers = user_and_headers

    response = client.post(
        "/documents",
        files={"file": ("empty.pptx", b"", PPTX_TYPE)},
        headers=headers,
    )

    assert response.status_code == 400
    assert response.json()["detail"] == "Uploaded file is empty"


def test_upload_rejects_oversized_pptx(user_and_headers):
    _, headers = user_and_headers

    response = client.post(
        "/documents",
        files={"file": ("huge.pptx", b"x" * (MAX_UPLOAD_BYTES + 1), PPTX_TYPE)},
        headers=headers,
    )

    assert response.status_code == 400
    assert "too large" in response.json()["detail"].lower()


def test_uploaded_pptx_can_generate_summaries(user_and_headers):
    """Everything after extraction only reads Document.extracted_text,
    so a .pptx feeds summary generation the same as a PDF. Gemini is
    mocked, but the prompt it would get must carry the slide text.
    """
    user, headers = user_and_headers
    client.post(
        "/documents",
        files={"file": ("lecture-1.pptx", make_pptx_with_text(), PPTX_TYPE)},
        headers=headers,
    )
    document_id = _only_document(user).id

    with patch("app.services.summary.generate_structured") as mock_generate:
        mock_generate.return_value = SummaryContent(text="a generated summary")

        response = client.post(
            f"/documents/{document_id}/generate-summaries", headers=headers
        )

    assert response.status_code == 202
    assert "Mitochondria" in mock_generate.call_args.args[0]
    listed = client.get(f"/documents/{document_id}/summaries", headers=headers)
    assert len(listed.json()) == 3
