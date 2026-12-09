# US-004: Flashcard set deletion

**Owner:** Daria Goliasova
**Reviewer:** Nyla Eyob
**Issue:** #15
**Related:** ADR-0004, US-003
**Status:** Proposed

## Story
As a student, I want to delete a flashcard set I no longer need, so that my list of sets stays tidy.

## Acceptance criteria
1. Given I am viewing one of my sets, when I click **Delete set**, then I am asked to confirm before anything is deleted.
2. Given I confirm, then the set is deleted, it disappears from **Flashcard sets**, and I am taken back to that list.
3. Given I delete a set, then the flashcards that were in it are **not** deleted. They're still on their documents and in any other sets.
4. Given I cancel the confirmation, then nothing changes.
5. Given a set belongs to another user, when I try to delete it, then I get a 404 and the set is not deleted.
6. Given I am not logged in, when I try to delete a set, then I get a 401.

## Tests
Backend tests for criteria 2, 3, 5 and 6 (`DELETE /flashcard-sets/{id}`). Criteria 1 and 4 are checked by hand.
