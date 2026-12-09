# US-001: PowerPoint (.pptx) upload and validation

**Owner:** TyKhori Cabiness
**Reviewer:** Delina Gebrehiwot
**Issue:** #2
**Related:** ADR-0001
**Status:** Proposed

## Story
As a student, I want to upload my lecture slides as PowerPoint (.pptx) files, not just PDFs, so that I can make summaries, flashcards and practice tests from slides without converting them first.

## Acceptance criteria
1. Given I upload a valid `.pptx` file under 20 MB, then it is accepted, and its text is extracted from every slide in slide order, including the speaker notes.
2. Given text was extracted from a `.pptx`, then I can generate summaries, flashcards and practice tests from it, the same as from a PDF.
3. Given I upload a file that isn't a PDF or `.pptx` (for example `.ppt`, `.docx` or `.png`), then I get a 400 error saying which formats are supported.
4. Given a file named `.pptx` that isn't really a PowerPoint file (for example a renamed PDF or a broken file), then it is rejected or marked `extraction_failed`, never stuck at `processing`.
5. Given a `.pptx` over 20 MB or an empty file, then I get the same 400 errors as for a PDF.
6. Given a `.pptx` whose slides are only pictures, then the status becomes `no_text_found`.
7. The upload page's file picker accepts `.pdf` and `.pptx`.

## Tests
Backend tests upload small sample `.pptx` files and check the extracted text and statuses (criteria 1 and 3 to 6). Criteria 2 and 7 are checked by hand.
