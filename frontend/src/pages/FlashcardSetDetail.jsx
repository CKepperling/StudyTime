import { useEffect, useState } from "react";
import { Link, useParams } from "react-router-dom";
import { getFlashcardSet, removeCardFromSet } from "../api/flashcardSets";

// One flashcard set and its cards (US-002). Delete and download for a
// whole set are US-004 and US-005.
export default function FlashcardSetDetail() {
  const { setId } = useParams();
  const [flashcardSet, setFlashcardSet] = useState(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState(null);

  useEffect(() => {
    getFlashcardSet(setId)
      .then(setFlashcardSet)
      .catch((err) => setError(err.message))
      .finally(() => setLoading(false));
  }, [setId]);

  async function handleRemove(card) {
    setError(null);
    try {
      await removeCardFromSet(setId, card.id);
      setFlashcardSet((prev) => ({
        ...prev,
        flashcards: prev.flashcards.filter((c) => c.id !== card.id),
      }));
    } catch (err) {
      setError(err.message);
    }
  }

  return (
    <div>
      <Link to="/sets" style={backLinkStyle}>
        ← All sets
      </Link>

      {loading && <p>Loading set…</p>}
      {error && <p style={{ color: "#9c3b2c" }}>{error}</p>}

      {flashcardSet && (
        <>
          <h1>{flashcardSet.name}</h1>
          {flashcardSet.flashcards.length === 0 ? (
            <p>
              This set is empty. Open a document&apos;s flashcards and use <b>Add to set</b>.
            </p>
          ) : (
            <table style={{ width: "100%", borderCollapse: "collapse" }}>
              <thead>
                <tr style={{ textAlign: "left", borderBottom: "1px solid var(--border)" }}>
                  <th style={thStyle}>Front</th>
                  <th style={thStyle}>Back</th>
                  <th style={thStyle}>From</th>
                  <th style={thStyle} aria-label="Actions" />
                </tr>
              </thead>
              <tbody>
                {flashcardSet.flashcards.map((card) => (
                  <tr key={card.id} style={{ borderBottom: "1px solid var(--border)" }}>
                    <td style={tdStyle}>{card.front}</td>
                    <td style={tdStyle}>{card.back}</td>
                    <td style={tdStyle}>
                      <Link
                        to={`/documents/${card.document_id}/flashcards`}
                        style={{ color: "var(--accent)" }}
                      >
                        Document
                      </Link>
                    </td>
                    <td style={tdStyle}>
                      <button type="button" onClick={() => handleRemove(card)} style={removeStyle}>
                        Remove
                      </button>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          )}
        </>
      )}
    </div>
  );
}

const backLinkStyle = {
  display: "inline-block",
  marginBottom: 16,
  fontSize: 14,
  color: "var(--accent)",
  textDecoration: "none",
};

const removeStyle = {
  padding: "4px 10px",
  fontSize: 13,
  border: "1px solid var(--border)",
  borderRadius: 6,
  background: "transparent",
  color: "inherit",
  cursor: "pointer",
};

const thStyle = { padding: "8px 4px", fontSize: 13, fontWeight: 600 };
const tdStyle = { padding: "8px 4px", fontSize: 14 };
