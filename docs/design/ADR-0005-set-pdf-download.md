# ADR-0005: Build the set PDF on the backend with fpdf2

**Status:** Proposed
**Date:** 2026-12-09
**Owner:** Ryan Cochling
**Reviewer:** Daria Goliasova
**Related:** US-005, ADR-0003

## Context
Students want to download a flashcard set as a PDF to print or study offline (US-005, issue #16). ADR-0003 already loads a set and its cards for `GET /flashcard-sets/{id}`, including the ownership check.

## Decision
- Add `GET /flashcard-sets/{id}/pdf` to `backend/app/api/flashcard_sets.py`. It reuses `_get_owned_set` (404 for another user's set) and builds the PDF with **fpdf2**: the set's name as a title, then each card's front and back, with long text wrapping.
- It uses a bundled Unicode font (DejaVu Sans), so accents and symbols show correctly.
- It returns `application/pdf` with `Content-Disposition: attachment; filename="<set-name>.pdf"`. The filename is made safe: lowercase, with letters, numbers and dashes only.
- The frontend **Download PDF** button on the set page fetches the file with the login token, then saves it with a temporary `blob:` link. A plain link wouldn't send the `Authorization` header.
- Add `fpdf2` to `requirements.txt`, pinned to an exact version.

## Alternatives considered
- **The browser's print-to-PDF (`window.print()`):** rejected. The layout depends on each browser, the student has to pick "Save as PDF" themselves, and it can't be tested with pytest.
- **ReportLab:** rejected. It's bigger and more complex than this needs. fpdf2 is pure Python and small.
- **Render HTML to PDF (WeasyPrint):** rejected. It needs system libraries in the Docker image and CI.
- **CSV instead of PDF:** rejected because the team chose PDF for printing. CSV could be added later for importing into other apps.

## Consequences
- **Good:** one testable endpoint that gives the same layout in every browser, and it reuses ADR-0003's ownership check.
- **Cost:** one new dependency and a font file in the repo. Changing the layout means editing Python code.
