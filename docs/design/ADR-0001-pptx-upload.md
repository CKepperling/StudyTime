# ADR-0001: Extract PowerPoint text with python-pptx

**Status:** Proposed
**Date:** 2026-12-09
**Owner:** TyKhori Cabiness
**Reviewer:** Delina Gebrehiwot
**Related:** US-001

## Context
Students want to upload lecture slides as `.pptx` files (US-001, issue #2). Today `upload_document` in `backend/app/api/documents.py` only accepts `application/pdf`, saves files as `<uuid>.pdf`, and `extract_document_text` in `backend/app/workers/tasks.py` reads them with pypdf. Everything after extraction (summaries, flashcards, practice tests) only uses `Document.extracted_text`.

## Decision
- **Validation in `upload_document`:** accept a file when its extension is `.pdf` or `.pptx` **and** its content type matches (`application/pdf` or `application/vnd.openxmlformats-officedocument.presentationml.presentation`). The 20 MB limit and the empty-file check stay the same.
- **Storage:** save the file as `<uuid>.<ext>`, keeping the real extension, so the worker knows how to read it.
- **Extraction:** a new `backend/app/services/extraction.py` picks a reader by extension. PDFs still use pypdf. `.pptx` files use **python-pptx**, reading every text frame and table on each slide, plus the speaker notes, in slide order.
- **Bad files:** if python-pptx can't open the file (a renamed or broken file), the document is marked `extraction_failed`, the same as an unreadable PDF.
- Add `python-pptx` to `requirements.txt`, pinned to an exact version like the other packages.

## Alternatives considered
- **Convert slides to PDF with LibreOffice, then use pypdf:** rejected. LibreOffice is a large system package for the Docker image and CI, and it's slower.
- **A general library such as `unstructured` or Apache Tika:** rejected. Both are heavy, and Tika needs Java. python-pptx is small and does just this.
- **Also support old `.ppt` files:** rejected. `.ppt` is an older binary format that python-pptx can't read, and the error message tells students to save as `.pptx`.

## Consequences
- **Good:** summaries, flashcards and practice tests work with slides with no other changes. Adding another format later is one more reader in `extraction.py`.
- **Cost:** one new dependency. Text inside pictures isn't extracted, since that would need OCR.
