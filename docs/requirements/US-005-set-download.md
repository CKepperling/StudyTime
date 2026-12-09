# US-005: Flashcard set download

**Owner:**
**Issue:** #16
**Related:** ADR-0005, US-002
**Status:** Proposed

## Story
As a student, I want to download a flashcard set as a file, so that I can study it offline or import it into another flashcard app.

## Acceptance criteria
1. Given I am viewing one of my sets, when I click **Download**, then a CSV file downloads.
2. Given the file, then it has a header row `front,back` and one row per card in the set.
3. Given a card has commas, quotes or line breaks, then the file still opens correctly in Excel, Google Sheets and Anki.
4. Given the file, then its name is based on the set's name (for example `biology-exam-1.csv`).
5. Given a set has no cards, then the file has only the header row.
6. Given a set belongs to another user, when I try to download it, then I get a 404.
7. Given I am not logged in, when I try to download a set, then I get a 401.

## Tests
Backend tests for criteria 2 to 7 (`GET /flashcard-sets/{id}/download`). Criterion 1 is checked by hand.
