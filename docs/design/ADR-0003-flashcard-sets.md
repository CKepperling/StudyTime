# ADR-0003: Flashcard sets as their own table, linked to cards many-to-many

**Status:** Accepted
**Date:** 2026-12-09
**Owner:** Nyla Eyob
**Reviewer:** TyKhori Cabiness
**Related:** US-003, US-004, US-005

## Context
Students want to save their best flashcards into named sets (US-003, issue #14). Two more enhancements build on those sets: deleting a set (US-004, #15) and downloading one as a PDF (US-005, #16).

Today every flashcard belongs to one document, and documents belong to a user. A set needs to hold cards from several documents. Regenerating a document's AI flashcards deletes all of its AI cards, so a card a student picked out could be lost.

## Decision
- **New table `flashcard_sets`:** id, user_id, name (1 to 100 characters) and created_at. Each set belongs to one user.
- **New join table `flashcard_set_items`:** set_id and flashcard_id. This makes it many-to-many, so a card can be in several sets and a set can hold cards from any of the user's documents. Both foreign keys use `ON DELETE CASCADE`, so deleting a card or a set removes its links at the database level, even for bulk deletes that skip the ORM.
- The Alembic migration is `c3d9a1f2e6b4`.
- **New router at `backend/app/api/flashcard_sets.py`:**
  - `POST /flashcard-sets` creates a set.
  - `GET /flashcard-sets` lists sets, newest first, with a card count each.
  - `GET /flashcard-sets/{id}` returns a set and its cards.
  - `POST /flashcard-sets/{id}/cards` adds a card. Adding a card that's already in the set does nothing.
  - `DELETE /flashcard-sets/{id}/cards/{card_id}` removes a card from the set without deleting the card.
- **Ownership:** a set must belong to the current user, and a card must belong to one of their documents. Otherwise the request gets a 404, the same as the other flashcard endpoints, so it doesn't reveal whether the set or card exists.
- **Regenerating:** `generate_flashcards_task` keeps AI cards that are in any set.
- **Frontend:** an **Add to set** menu on each row of a document's flashcard list (`AddToSet.jsx`), including **+ New set…**; a **Flashcard sets** page at `/sets`; and a page for each set at `/sets/:id`.

## Alternatives considered
- **A `saved` true/false column on each flashcard:** this was the first version of PR #22. Rejected because it gives one unnamed list per user, and US-004 and US-005 need named sets to delete and download.
- **A `set_id` column on each flashcard (one set per card):** rejected. A card couldn't be in two sets, like "Midterm" and "Final."
- **Copying cards into a set:** rejected. Each copy would have its own SM-2 review schedule, so reviewing one wouldn't update the other.

## Consequences
- **Good:** sets can hold any of the user's cards. US-004 can delete a set with one `DELETE` on `flashcard_sets` (the cascade removes its links but keeps the cards), and US-005 can build its PDF from the cards that `GET /flashcard-sets/{id}` already loads.
- **Cost:** two new tables, and one extra join to list sets with counts. Deleting a document still deletes its cards, so those cards also leave every set they were in.
