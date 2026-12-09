# ADR-0003: One text extractor per file type

**Status:** Proposed
**Date:** 2026-12-09
**Owner:**
**Related:** US-003

## Context
Students want to upload more than PDFs (US-003, issue #2). Today `upload_document` in `backend/app/api/documents.py` rejects anything that isn't `application/pdf`, saves the file as `<uuid>.pdf`, and `extract_document_text` in `backend/app/workers/tasks.py` reads it with pypdf. Everything after extraction (summaries, flashcards, practice tests) only uses `Document.extracted_text`, so it doesn't care about the original format.

## Decision
- Add a small extraction module, `backend/app/services/extraction.py`, with one function per type, chosen by file extension:
  - PDF: pypdf (unchanged)
  - `.docx`: python-docx
  - `.pptx`: python-pptx (slide by slide)
  - `.txt`: decoded as UTF-8
- The upload endpoint checks the extension against an allowed list (and the content type), and saves the file as `<uuid>.<ext>`, keeping the real extension.
- `extract_document_text` calls the extractor for the file's type. Failures still set `extraction_failed`.
- Add `python-docx` and `python-pptx` to `requirements.txt`, pinned to exact versions like the other packages.

## Alternatives considered
- **Convert everything to PDF first (for example with LibreOffice):** rejected. It needs a large system package in the Docker image and CI, and it's slower.
- **One general library such as `unstructured` or Apache Tika:** rejected. Both are heavy, and Tika needs Java. Three small libraries cover the formats students actually use.
- **OCR for images and scanned PDFs:** out of scope here. It's a separate, much bigger task.

## Consequences
- **Good:** summaries, flashcards and practice tests work with the new formats with no changes. A new format later is one more function.
- **Cost:** two new dependencies. The old `.doc` and `.ppt` formats aren't supported, and the error message has to say so clearly.
