# ADR-0005: Download a set as CSV from the backend

**Status:** Proposed
**Date:** 2026-12-09
**Owner:**
**Related:** US-005, ADR-0002

## Context
Students want to download flashcard sets (US-005, issue #16). ADR-0002's `GET /flashcard-sets/{id}` already returns a set's cards. The download should open in spreadsheets and import into flashcard apps like Anki and Quizlet.

## Decision
- **Format:** CSV with a `front,back` header. It opens in Excel and Google Sheets, and Anki and Quizlet can import it.
- Add `GET /flashcard-sets/{id}/download` to `backend/app/api/flashcard_sets.py`. It reuses `_get_owned_set` (404 for another user's set) and builds the file with Python's `csv` module, which handles commas, quotes and line breaks.
- It returns `text/csv` with `Content-Disposition: attachment; filename="<set-name>.csv"`. The filename is made safe: lowercase, with letters, numbers and dashes only.
- The frontend **Download** button fetches the file with the login token, then saves it with a temporary `blob:` link. A plain link wouldn't send the `Authorization` header.

## Alternatives considered
- **Build the CSV in the browser from the set data:** rejected. It works, but CSV escaping is easy to get wrong in hand-written JavaScript. A backend endpoint can be tested with pytest, like every other endpoint.
- **Anki's `.apkg` format:** rejected. It's a zipped SQLite database, which is much more work, and Anki already imports CSV.
- **JSON or PDF:** rejected. JSON isn't useful to most students, and a PDF can't be imported anywhere.

## Consequences
- **Good:** a small, testable endpoint whose file works in common tools.
- **Cost:** CSV is plain text only, so formatting and images aren't kept. The SM-2 review progress isn't included.
