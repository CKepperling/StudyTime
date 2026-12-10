"""Text extraction for uploaded documents (US-001 / ADR-0001).

extract_text() picks a reader by the stored file's extension - the
upload endpoint saves files as <uuid>.pdf or <uuid>.pptx for exactly
this reason. Supporting another format later means adding one more
reader to READERS below.
"""

from pathlib import Path

from pptx import Presentation
from pptx.shapes.group import GroupShape
from pypdf import PdfReader
from pypdf.errors import PdfReadError


class ExtractionError(Exception):
    """The file couldn't be read at all - corrupt, encrypted, not really
    the format its extension claims, or missing from disk. The worker
    turns this into the "extraction_failed" status.
    """


def extract_pdf_text(path: Path) -> str:
    try:
        reader = PdfReader(str(path))
        return "\n\n".join(page.extract_text() or "" for page in reader.pages)
    except (PdfReadError, FileNotFoundError, OSError) as exc:
        raise ExtractionError(str(exc)) from exc


def _shape_texts(shape) -> list[str]:
    """Every piece of text in one shape: its text frame, each table
    cell, or - for a group - the shapes grouped inside it.
    """
    if isinstance(shape, GroupShape):
        return [text for inner in shape.shapes for text in _shape_texts(inner)]
    if shape.has_text_frame:
        return [shape.text_frame.text]
    if getattr(shape, "has_table", False):
        return [cell.text for row in shape.table.rows for cell in row.cells]
    return []


def extract_pptx_text(path: Path) -> str:
    """Text from every slide in slide order, speaker notes included.

    Pictures are skipped (that would need OCR), so a deck that's only
    images comes back as an empty string - the worker records that as
    "no_text_found", same as an image-only PDF.
    """
    try:
        presentation = Presentation(str(path))
        slides = []
        for slide in presentation.slides:
            texts = [text for shape in slide.shapes for text in _shape_texts(shape)]
            if slide.has_notes_slide and slide.notes_slide.notes_text_frame:
                texts.append(slide.notes_slide.notes_text_frame.text)
            slides.append("\n".join(text for text in texts if text.strip()))
    except Exception as exc:
        # python-pptx has no single error type for "this isn't a
        # PowerPoint file" - a renamed PDF raises a zip error, a broken
        # package a KeyError or XML error, a missing file its own
        # PackageNotFoundError. Any of them means the same thing here.
        raise ExtractionError(str(exc)) from exc

    return "\n\n".join(slides)


READERS = {
    ".pdf": extract_pdf_text,
    ".pptx": extract_pptx_text,
}


def extract_text(path: Path) -> str:
    """Extract a file's text with the reader for its extension.

    Raises ExtractionError if there's no reader for that extension or
    the file can't be read.
    """
    reader = READERS.get(path.suffix.lower())
    if reader is None:
        raise ExtractionError(f"No text reader for {path.suffix or 'extensionless'} files")
    return reader(path)
