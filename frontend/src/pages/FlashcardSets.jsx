import { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { createFlashcardSet, listFlashcardSets } from "../api/flashcardSets";

// All of the user's flashcard sets, with a form to create one (US-003).
export default function FlashcardSets() {
  const [sets, setSets] = useState([]);
  const [loading, setLoading] = useState(true);
  const [loadError, setLoadError] = useState(null);

  const [name, setName] = useState("");
  const [creating, setCreating] = useState(false);
  const [createError, setCreateError] = useState(null);

  useEffect(() => {
    listFlashcardSets()
      .then(setSets)
      .catch((err) => setLoadError(err.message))
      .finally(() => setLoading(false));
  }, []);

  async function handleCreate(event) {
    event.preventDefault();
    if (!name.trim()) return;
    setCreating(true);
    setCreateError(null);
    try {
      const created = await createFlashcardSet(name.trim());
      setSets((prev) => [{ ...created, card_count: 0 }, ...prev]);
      setName("");
    } catch (err) {
      setCreateError(err.message);
    } finally {
      setCreating(false);
    }
  }

  return (
    <div>
      <h1>Flashcard sets</h1>
      <p style={{ fontSize: 14, marginBottom: 20 }}>
        Group your best flashcards from any document. Add cards from a document&apos;s
        flashcard list with the <b>Add to set</b> menu.
      </p>

      <form onSubmit={handleCreate} style={{ display: "flex", gap: 8, maxWidth: 480, marginBottom: 24 }}>
        <input
          type="text"
          placeholder="New set name, e.g. Biology exam 1"
          value={name}
          onChange={(event) => setName(event.target.value)}
          maxLength={100}
          style={{ ...inputStyle, flex: 1 }}
        />
        <button type="submit" disabled={creating || !name.trim()} style={buttonStyle}>
          {creating ? "Creating…" : "Create set"}
        </button>
      </form>
      {createError && <p style={{ color: "#9c3b2c", fontSize: 14 }}>{createError}</p>}

      {loading && <p>Loading sets…</p>}
      {loadError && <p style={{ color: "#9c3b2c" }}>{loadError}</p>}
      {!loading && !loadError && sets.length === 0 && <p>No sets yet. Create your first one above.</p>}

      {sets.length > 0 && (
        <ul style={{ listStyle: "none", padding: 0, margin: 0, maxWidth: 640 }}>
          {sets.map((set) => (
            <li key={set.id} style={{ borderBottom: "1px solid var(--border)" }}>
              <Link
                to={`/sets/${set.id}`}
                style={{
                  display: "flex",
                  justifyContent: "space-between",
                  padding: "12px 4px",
                  color: "inherit",
                  textDecoration: "none",
                }}
              >
                <span style={{ fontWeight: 600 }}>{set.name}</span>
                <span style={{ fontSize: 14, opacity: 0.75 }}>
                  {set.card_count} {set.card_count === 1 ? "card" : "cards"}
                </span>
              </Link>
            </li>
          ))}
        </ul>
      )}
    </div>
  );
}

const buttonStyle = {
  padding: "8px 14px",
  fontSize: 14,
  fontWeight: 600,
  border: "none",
  borderRadius: 6,
  background: "var(--accent)",
  color: "#fff",
  cursor: "pointer",
};

const inputStyle = {
  padding: "8px 10px",
  fontSize: 14,
  borderRadius: 6,
  border: "1px solid var(--border)",
  background: "transparent",
  color: "inherit",
};
