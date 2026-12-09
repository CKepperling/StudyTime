# US-005: Flashcard set PDF download

**Owner:** Ryan Cochling
**Reviewer:** Daria Goliasova
**Issue:** #16
**Related:** ADR-0005, US-003
**Status:** Proposed

## Story
As a student, I want to download a flashcard set as a PDF, so that I can print it or study it offline.

## Acceptance criteria
1. Given I am viewing one of my sets, when I click **Download PDF**, then a PDF file downloads.
2. Given the PDF, then it shows the set's name as a title and every card in the set, with each card's front (question) and back (answer).
3. Given a card has long text or special characters (accents, symbols, quotes), then the text wraps and shows correctly, without being cut off.
4. Given the file, then its name is based on the set's name (for example `biology-exam-1.pdf`).
5. Given a set has no cards, then the PDF still downloads and says the set is empty.
6. Given a set belongs to another user, when I try to download it, then I get a 404.
7. Given I am not logged in, when I try to download a set, then I get a 401.

## Tests
Backend tests for criteria 2 and 4 to 7 (`GET /flashcard-sets/{id}/pdf`): check the response type and filename, and read the PDF's text to confirm the cards are in it. Criteria 1 and 3 are checked by hand.
