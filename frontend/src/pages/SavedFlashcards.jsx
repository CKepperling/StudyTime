import { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { listSavedFlashcards, setFlashcardSaved } from "../api/flashcards";
import SaveButton from "../components/SaveButton";

// Every flashcard the user starred, from all of their documents (US-002).
export default function SavedFlashcards() {
  const [flashcards, setFlashcards] = useState([]);
  const [loading, setLoading] = useState(true);
  const [loadError, setLoadError] = useState(null);

  useEffect(() => {
    listSavedFlashcards()
      .then(setFlashcards)
      .catch((err) => setLoadError(err.message))
      .finally(() => setLoading(false));
  }, []);

  async function handleUnsave(card) {
    await setFlashcardSaved(card.id, false);
    setFlashcards((prev) => prev.filter((c) => c.id !== card.id));
  }

  return (
    <div>
      <h1>Saved flashcards</h1>

      {loading && <p>Loading saved flashcards…</p>}
      {loadError && <p style={{ color: "#9c3b2c" }}>{loadError}</p>}

      {!loading && !loadError && flashcards.length === 0 && (
        <p>No saved flashcards yet. Click the ☆ next to any flashcard to save it.</p>
      )}

      {flashcards.length > 0 && (
        <table style={{ width: "100%", borderCollapse: "collapse" }}>
          <thead>
            <tr style={{ textAlign: "left", borderBottom: "1px solid var(--border)" }}>
              <th style={thStyle} aria-label="Saved" />
              <th style={thStyle}>Front</th>
              <th style={thStyle}>Back</th>
              <th style={thStyle}>Document</th>
            </tr>
          </thead>
          <tbody>
            {flashcards.map((card) => (
              <tr key={card.id} style={{ borderBottom: "1px solid var(--border)" }}>
                <td style={tdStyle}>
                  <SaveButton saved onToggle={() => handleUnsave(card)} />
                </td>
                <td style={tdStyle}>{card.front}</td>
                <td style={tdStyle}>{card.back}</td>
                <td style={tdStyle}>
                  <Link
                    to={`/documents/${card.document_id}/flashcards`}
                    style={{ color: "var(--accent)" }}
                  >
                    Open
                  </Link>
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      )}
    </div>
  );
}

const thStyle = { padding: "8px 4px", fontSize: 13, fontWeight: 600 };
const tdStyle = { padding: "8px 4px", fontSize: 14 };
