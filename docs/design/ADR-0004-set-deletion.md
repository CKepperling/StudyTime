# ADR-0004: Delete a set and let the database remove its links

**Status:** Proposed
**Date:** 2026-12-09
**Owner:** Daria Goliasova
**Reviewer:** Nyla Eyob
**Related:** US-004, ADR-0003

## Context
Students want to delete flashcard sets (US-004, issue #15). ADR-0003 stores sets in `flashcard_sets` and links them to cards in `flashcard_set_items`, which has `ON DELETE CASCADE` on both foreign keys. A card can be in several sets, and it always still belongs to its document.

## Decision
- Add `DELETE /flashcard-sets/{id}` to `backend/app/api/flashcard_sets.py`. It reuses `_get_owned_set`, so another user's set returns 404. It deletes the set row and returns 204.
- The cascade on `flashcard_set_items` removes the set's links. The flashcards themselves are untouched.
- Frontend: a **Delete set** button on the set page (`FlashcardSetDetail.jsx`) with a confirmation step. After deleting, it goes back to `/sets`.

## Alternatives considered
- **Soft delete (a `deleted_at` column):** rejected. There's no undo or trash feature, so it would only add a column and a filter on every query.
- **Also delete the cards in the set:** rejected. Cards belong to documents and can be in other sets, so a student would lose cards they still wanted.

## Consequences
- **Good:** one small endpoint and one button, and it reuses US-003's ownership check and cascade.
- **Cost:** deleting is permanent, so the confirmation step matters.
