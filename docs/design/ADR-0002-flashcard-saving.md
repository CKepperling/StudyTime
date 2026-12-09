# ADR-0002: Store "saved" as a column on the flashcard

**Status:** Accepted
**Date:** 2026-12-09
**Owner:** Nyla Eyob
**Related:** US-002

## Context
Students want to keep the flashcards they find most useful (US-002). Flashcards already live in the `flashcards` table, and each one belongs to a document, which belongs to a user. Regenerating a document's AI flashcards deletes all of its AI-generated cards, so a good AI card could be lost with no way to keep it.

## Decision
- Add a `saved` boolean column to `flashcards` (default `false`), with Alembic migration `c3d9a1f2e6b4`.
- Add three endpoints in `backend/app/api/flashcards.py`:
  - `PUT /flashcards/{id}/save` saves a card.
  - `DELETE /flashcards/{id}/save` unsaves it.
  - `GET /flashcards/saved` lists the user's saved cards from all documents.
  Ownership is checked through the card's document, like every other flashcard endpoint, and another user's card returns 404.
- `generate_flashcards_task` skips saved cards when it clears old AI cards before regenerating.
- On the frontend, a ☆/★ button (`SaveButton.jsx`) is added to the flashcard list, along with a new **Saved flashcards** page at `/saved`.

## Alternatives considered
- **A separate `saved_flashcards` table (user ID + card ID):** rejected. Each card has only one owner, so a join table adds a model, a migration and more queries without any benefit.
- **Named decks or folders:** rejected for now. They need create, rename and delete screens, which is too much for this sprint. A `saved` flag doesn't block adding decks later.
- **Copying the card when it's saved:** rejected. It would split the SM-2 review history across two copies of the same card.

## Consequences
- **Good:** a small change (one column, three endpoints), it reuses existing ownership checks, and saved cards survive regeneration.
- **Cost:** there's only one saved list per user, with no grouping. Deleting a document still deletes its saved cards, because cards belong to documents.
