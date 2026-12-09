# US-003: Support additional file formats

**Owner:**
**Issue:** #2
**Related:** ADR-0003
**Status:** Proposed

## Story
As a student, I want to upload Word documents, PowerPoint slides and plain text files, not just PDFs, so that I can study from my lecture notes in whatever format I have them.

## Acceptance criteria
1. Given I upload a `.docx`, `.pptx` or `.txt` file under 20 MB, then it is accepted and its text is extracted, just like a PDF.
2. Given an uploaded `.pptx`, then the extracted text includes the text from every slide, in slide order.
3. Given text was extracted from a new format, then I can generate summaries, flashcards and practice tests from it, the same as a PDF.
4. Given I upload an unsupported type (for example `.png` or `.zip`), then I get a 400 error listing the supported formats.
5. Given a file that is corrupt or can't be read, then the document's status becomes `extraction_failed`, not stuck at `processing`.
6. Given a supported file with no text in it, then the status becomes `no_text_found`.
7. The upload page's file picker lists the new formats.

## Tests
Backend tests upload a small sample of each format and check the extracted text (criteria 1, 2, 4, 5 and 6). Criteria 3 and 7 are checked by hand.
