import uuid
from pathlib import Path

from fastapi import APIRouter, Depends, File, HTTPException, UploadFile, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.api.deps import get_current_user
from app.db import get_db
from app.models.document import Document
from app.models.flashcard import Flashcard, FlashcardSource
from app.models.practice_test import PracticeTest
from app.models.summary import Summary
from app.models.user import User
from app.schemas.document import DocumentOut
from app.schemas.flashcard import FlashcardCreate, FlashcardOut
from app.schemas.practice_test import PracticeTestSummaryOut
from app.schemas.summary import SummaryOut
from app.storage import UPLOAD_DIR
from app.workers.tasks import (
    extract_document_text,
    generate_flashcards_task,
    generate_practice_test_task,
    generate_summaries,
)

router = APIRouter(prefix="/documents", tags=["documents"])

# Generous enough for lecture-slide PDFs; just a backstop against
# someone filling the disk with one absurd upload. The extraction
# worker may end up wanting its own, separate limit for how much text
# it's willing to process.
MAX_UPLOAD_BYTES = 20 * 1024 * 1024  # 20 MB

# Extension -> the content type it has to arrive with (US-001 / ADR-0001).
# Checking both means a file renamed to .pptx, or sent with a misleading
# content type, doesn't get through on just one of them.
SUPPORTED_UPLOAD_TYPES = {
    ".pdf": "application/pdf",
    ".pptx": "application/vnd.openxmlformats-officedocument.presentationml.presentation",
}


@router.post("", response_model=DocumentOut, status_code=status.HTTP_201_CREATED)
async def upload_document(
    file: UploadFile = File(...),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    if file.filename:
        extension = Path(file.filename).suffix.lower()
    else:
        # No original name to read an extension from (only reachable by
        # calling this handler directly - see test_documents_edge_cases),
        # so go by the content type alone.
        extension = next(
            (ext for ext, ctype in SUPPORTED_UPLOAD_TYPES.items() if ctype == file.content_type),
            "",
        )

    if (
        extension not in SUPPORTED_UPLOAD_TYPES
        or SUPPORTED_UPLOAD_TYPES[extension] != file.content_type
    ):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Only PDF (.pdf) and PowerPoint (.pptx) files are supported. "
            "Save older .ppt slides as .pptx first.",
        )

    contents = await file.read()

    if len(contents) == 0:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Uploaded file is empty",
        )

    if len(contents) > MAX_UPLOAD_BYTES:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="File is too large (max 20MB)",
        )

    # A random name on disk - not the user's original filename - so two
    # people uploading "notes.pdf" never collide, and nobody can request
    # another user's file just by guessing its display name. The real
    # extension is kept so the extraction worker knows which reader to use.
    storage_path = f"{uuid.uuid4().hex}{extension}"
    (UPLOAD_DIR / storage_path).write_bytes(contents)

    document = Document(
        user_id=current_user.id,
        filename=file.filename or storage_path,
        storage_path=storage_path,
        status="pending",
    )
    db.add(document)
    db.commit()
    db.refresh(document)

    # Hand off to the Celery worker rather than extracting text inline
    # here - a multi-page PDF can take real time to process, and this
    # request shouldn't make the person wait on it just to get back
    # "yes, I received your file."
    extract_document_text.delay(document.id)

    return document


@router.get("", response_model=list[DocumentOut])
def list_documents(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Every document the CURRENT user uploaded - never another user's.

    Filtering by current_user.id here (rather than trusting a query
    param) is what stops one logged-in user from listing or paging
    through everyone else's uploads.
    """
    documents = (
        db.execute(
            select(Document)
            .where(Document.user_id == current_user.id)
            .order_by(Document.created_at.desc())
        )
        .scalars()
        .all()
    )
    return documents


@router.get("/{document_id}", response_model=DocumentOut)
def get_document(
    document_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """A single document's own status/metadata - what the document
    detail page loads first, before its summaries and flashcards.

    Same 404-not-empty-list reasoning as the other per-document
    endpoints below: a caller can't tell "doesn't exist" apart from
    "not yours" by trying different ids.
    """
    document = db.get(Document, document_id)
    if document is None or document.user_id != current_user.id:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Document not found"
        )
    return document


@router.delete("/{document_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_document(
    document_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Delete a document and everything generated from it.

    db.delete(document) alone is enough to remove every summary,
    flashcard (and each flashcard's own review_logs), note, and
    practice test (and each test's own questions) too - see the
    cascade="all, delete-orphan" set on Document's relationships
    (and Flashcard.review_logs, PracticeTest.questions) in the
    models. Nothing here has to manually delete four tables in the
    right order itself.

    The progress dashboard needs no separate cleanup either - it
    computes its stats live from these same tables on every request
    (see services/progress.py), so once the underlying rows are gone,
    the next dashboard load simply reflects that automatically.

    The uploaded file on disk is a separate thing the database cascade
    can't touch, so it's removed explicitly, best-effort - if it's
    already missing for some reason, that's not a reason to fail the
    whole delete.
    """
    document = db.get(Document, document_id)
    if document is None or document.user_id != current_user.id:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Document not found"
        )

    try:
        (UPLOAD_DIR / document.storage_path).unlink()
    except FileNotFoundError:
        pass

    db.delete(document)
    db.commit()


@router.get("/{document_id}/flashcards", response_model=list[FlashcardOut])
def list_document_flashcards(
    document_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Every flashcard generated from one of the current user's documents.

    404s (rather than returning an empty list) when the document
    itself doesn't exist or belongs to someone else - same reasoning
    as flashcards.py's _get_owned_flashcard, so a caller can't tell
    "no cards yet" apart from "not your document" by trying IDs.
    """
    document = db.get(Document, document_id)
    if document is None or document.user_id != current_user.id:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Document not found"
        )

    flashcards = (
        db.execute(
            select(Flashcard)
            .where(Flashcard.document_id == document_id)
            .order_by(Flashcard.created_at.asc())
        )
        .scalars()
        .all()
    )
    return flashcards


@router.post(
    "/{document_id}/flashcards",
    response_model=FlashcardOut,
    status_code=status.HTTP_201_CREATED,
)
def create_manual_flashcard(
    document_id: int,
    flashcard_in: FlashcardCreate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Add a flashcard by hand to one of the current user's documents.

    Marked FlashcardSource.MANUAL so a later "regenerate AI flashcards"
    call (generate_flashcards_task) knows to leave this one alone
    instead of deleting it along with the AI-generated set.
    """
    document = db.get(Document, document_id)
    if document is None or document.user_id != current_user.id:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Document not found"
        )

    flashcard = Flashcard(
        document_id=document_id,
        front=flashcard_in.front,
        back=flashcard_in.back,
        source=FlashcardSource.MANUAL,
    )
    db.add(flashcard)
    db.commit()
    db.refresh(flashcard)

    return flashcard


@router.get("/{document_id}/summaries", response_model=list[SummaryOut])
def list_document_summaries(
    document_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Every summary generated for one of the current user's documents -
    typically three rows (easy/medium/hard) once generation has run.

    Same 404-not-empty-list reasoning as list_document_flashcards above:
    a caller shouldn't be able to distinguish "no summaries yet" from
    "not your document" by trying different ids.
    """
    document = db.get(Document, document_id)
    if document is None or document.user_id != current_user.id:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Document not found"
        )

    summaries = (
        db.execute(
            select(Summary)
            .where(Summary.document_id == document_id)
            .order_by(Summary.created_at.asc())
        )
        .scalars()
        .all()
    )
    return summaries


@router.post(
    "/{document_id}/generate-summaries", status_code=status.HTTP_202_ACCEPTED
)
def trigger_summary_generation(
    document_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Manually kick off summary generation (or regeneration) for a document.

    This is the deliberate "manual trigger" path instead of automatic
    generation on every upload - see AUTO_GENERATE_SUMMARIES in
    tasks.py for why. Calling this again after summaries already exist
    replaces them (generate_summaries deletes the old set first), so
    this endpoint doubles as "regenerate."
    """
    document = db.get(Document, document_id)
    if document is None or document.user_id != current_user.id:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Document not found"
        )

    if not document.extracted_text:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Document text hasn't been extracted yet - try again shortly",
        )

    generate_summaries.delay(document_id)
    return {"detail": "Summary generation started"}


@router.post(
    "/{document_id}/generate-flashcards", status_code=status.HTTP_202_ACCEPTED
)
def trigger_flashcard_generation(
    document_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Manually kick off AI flashcard generation (or regeneration) for a
    document - same manual-trigger reasoning as trigger_summary_generation
    above. Regenerating replaces only the AI-generated cards; anything the
    user added by hand through the manual-creation endpoint is untouched.
    """
    document = db.get(Document, document_id)
    if document is None or document.user_id != current_user.id:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Document not found"
        )

    if not document.extracted_text:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Document text hasn't been extracted yet - try again shortly",
        )

    generate_flashcards_task.delay(document_id)
    return {"detail": "Flashcard generation started"}


@router.get(
    "/{document_id}/practice-tests", response_model=list[PracticeTestSummaryOut]
)
def list_document_practice_tests(
    document_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Every practice test generated for one of the current user's
    documents - in practice just zero or one, since regenerating
    replaces the existing test rather than piling up new ones, but a
    list keeps this consistent with list_document_summaries/flashcards
    above and leaves room for a future "test history" feature.
    """
    document = db.get(Document, document_id)
    if document is None or document.user_id != current_user.id:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Document not found"
        )

    practice_tests = (
        db.execute(
            select(PracticeTest)
            .where(PracticeTest.document_id == document_id)
            .order_by(PracticeTest.created_at.desc())
        )
        .scalars()
        .all()
    )
    return [
        PracticeTestSummaryOut(
            id=test.id,
            document_id=test.document_id,
            created_at=test.created_at,
            question_count=len(test.questions),
        )
        for test in practice_tests
    ]


@router.post(
    "/{document_id}/generate-practice-test", status_code=status.HTTP_202_ACCEPTED
)
def trigger_practice_test_generation(
    document_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Manually kick off practice test generation (or regeneration) for a
    document - same manual-trigger reasoning as trigger_summary_generation
    and trigger_flashcard_generation above. Calling this again replaces
    the document's existing practice test with a brand new one.
    """
    document = db.get(Document, document_id)
    if document is None or document.user_id != current_user.id:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Document not found"
        )

    if not document.extracted_text:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Document text hasn't been extracted yet - try again shortly",
        )

    generate_practice_test_task.delay(document_id)
    return {"detail": "Practice test generation started"}