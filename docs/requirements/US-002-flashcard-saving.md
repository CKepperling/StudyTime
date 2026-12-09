# US-002: Save flashcards

**Owner:** Nyla Eyob
**Related:** ADR-0002
**Status:** Done

## Story
As a student, I want to save the flashcards I find most useful, so that I can find them in one place and don't lose them when I regenerate AI flashcards.

## Acceptance criteria
1. Given I am viewing a document's flashcards, when I click the ☆ next to a card, then it turns into ★ and the card is saved.
2. Given a card is saved, when I click its ★, then it is unsaved and the card itself is not deleted.
3. Given I have saved cards from several documents, when I open **Saved flashcards** in the sidebar, then I see every saved card from all of my documents, newest first.
4. Given I have no saved cards, when I open **Saved flashcards**, then I see a message telling me how to save one.
5. Given an AI-generated card is saved, when I regenerate that document's AI flashcards, then the saved card is kept and the unsaved AI cards are replaced.
6. Given a flashcard belongs to another user, when I try to save it or see it in my saved list, then I get a 404 and it never appears in my list.
7. Given I am not logged in, when I call the save or saved-list endpoints, then I get a 401.

## Tests
`backend/tests/test_saved_flashcards.py` covers criteria 2, 3, 5, 6 and 7, plus the default of new cards being unsaved. Criteria 1 and 4 are checked by hand in the browser.
