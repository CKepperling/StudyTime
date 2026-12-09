import { apiFetch } from "./client";

// Saveable flashcard sets (US-002 / ADR-0002).

export function listFlashcardSets() {
  return apiFetch("/flashcard-sets");
}

export function getFlashcardSet(setId) {
  return apiFetch(`/flashcard-sets/${setId}`);
}

export function createFlashcardSet(name) {
  return apiFetch("/flashcard-sets", {
    method: "POST",
    body: JSON.stringify({ name }),
  });
}

export function addCardToSet(setId, flashcardId) {
  return apiFetch(`/flashcard-sets/${setId}/cards`, {
    method: "POST",
    body: JSON.stringify({ flashcard_id: flashcardId }),
  });
}

export function removeCardFromSet(setId, flashcardId) {
  return apiFetch(`/flashcard-sets/${setId}/cards/${flashcardId}`, {
    method: "DELETE",
  });
}
