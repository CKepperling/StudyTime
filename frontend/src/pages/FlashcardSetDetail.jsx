import { useEffect, useState } from "react";
import { Link, useNavigate, useParams } from "react-router-dom";
import {
  downloadFlashcardSetPdf,
  getFlashcardSet,
  removeCardFromSet,
  deleteFlashcardSet,
} from "../api/flashcardSets";

// One flashcard set and its cards (US-003), with Download PDF (US-005).
// Deleting a whole set is US-004.
export default function FlashcardSetDetail() {
  const { setId } = useParams();
  const navigate = useNavigate();
  const [flashcardSet, setFlashcardSet] = useState(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState(null);
  const [downloading, setDownloading] = useState(false);
  const [deleting, setDeleting] = useState(false);

  useEffect(() => {
    getFlashcardSet(setId)
      .then(setFlashcardSet)
      .catch((err) => setError(err.message))
      .finally(() => setLoading(false));
  }, [setId]);

  async function handleDownload() {
    setError(null);
    setDownloading(true);
    try {
      await downloadFlashcardSetPdf(setId);
    } catch (err) {
      setError(err.message);
    } finally {
      setDownloading(false);
    }
  }

  async function handleDelete() {
    if (!window.confirm(`Delete "${flashcardSet.name}"? The cards inside will stay in your documents.`)) {
      return;
    }
    setError(null);
    setDeleting(true);
    try {
      await deleteFlashcardSet(setId);
      navigate("/sets");
    } catch (err) {
      setError(err.message);
      setDeleting(false);
    }
  }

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
          <div style={{ display: "flex", alignItems: "center", gap: 16, flexWrap: "wrap" }}>
            <h1>{flashcardSet.name}</h1>
            <button
              type="button"
              onClick={handleDownload}
              disabled={downloading}
              style={downloadStyle}
            >
              {downloading ? "Preparing PDF…" : "Download PDF"}
            </button>
            <button
              type="button"
              onClick={handleDelete}
              disabled={deleting || downloading}
              style={deleteSetStyle}
            >
              {deleting ? "Deleting…" : "Delete set"}
            </button>
          </div>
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

const downloadStyle = {
  padding: "8px 14px",
  fontSize: 14,
  fontWeight: 600,
  border: "none",
  borderRadius: 6,
  background: "var(--accent)",
  color: "#fff",
  cursor: "pointer",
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

const deleteSetStyle = {
  padding: "8px 14px",
  fontSize: 14,
  fontWeight: 600,
  border: "1px solid #9c3b2c",
  borderRadius: 6,
  background: "transparent",
  color: "#9c3b2c",
  cursor: "pointer",
};