import { apiFetch, apiFetchBlob } from "./client";

// Saveable flashcard sets (US-003 / ADR-0003).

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

export function deleteFlashcardSet(setId) {
  return apiFetch(`/flashcard-sets/${setId}`, {
    method: "DELETE",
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

// US-005 / ADR-0005: save a set as a PDF. A plain <a href> can't send
// the Authorization header, so fetch the file and hand the browser a
// temporary blob: link instead.
export async function downloadFlashcardSetPdf(setId) {
  const { blob, filename } = await apiFetchBlob(`/flashcard-sets/${setId}/pdf`);
  const url = URL.createObjectURL(blob);
  const link = document.createElement("a");
  link.href = url;
  link.download = filename || "flashcard-set.pdf";
  document.body.appendChild(link);
  link.click();
  link.remove();
  URL.revokeObjectURL(url);
}
