# US-003: Saveable flashcard sets

**Owner:** Nyla Eyob
**Reviewer:** TyKhori Cabiness
**Issue:** #14
**Related:** ADR-0003, US-004 (set deletion), US-005 (set PDF download)
**Status:** In review (PR #22)

## Story
As a student, I want to save my best flashcards into named sets, so that I can study them together and keep them when I regenerate AI flashcards.

## Acceptance criteria
1. Given I am on **Flashcard sets**, when I enter a name and click **Create set**, then the new set appears at the top of my list with 0 cards.
2. Given I try to create a set with a blank name or a name over 100 characters, then it is not created.
3. Given I am viewing a document's flashcards, when I pick a set from a card's **Add to set** menu, then the card is added and I see "Added to <set name>".
4. Given I pick **+ New set…** from a card's menu and enter a name, then the set is created and the card is added to it in one step.
5. Given a set, when I add cards from different documents, then they all show in that set.
6. Given a card is already in a set, when I add it again, then the set still has only one copy.
7. Given I open a set, when I click **Remove** on a card, then it leaves the set but the card itself is not deleted.
8. Given an AI-generated card is in a set, when I regenerate that document's AI flashcards, then that card is kept and the other AI cards are replaced.
9. Given I delete a document, then its cards are also removed from my sets.
10. Given a set belongs to another user, then I can't see it, open it or add cards to it (404), and I can't add another user's cards to my sets.
11. Given I am not logged in, when I call any set endpoint, then I get a 401.

## Tests
`backend/tests/test_flashcard_sets.py` (14 tests) covers criteria 1, 2 and 5 to 11 at the API level. Criteria 3 and 4 are checked by hand in the browser.

## Out of scope
Deleting a whole set (US-004, issue #15) and downloading a set as a PDF (US-005, issue #16) build on this.
