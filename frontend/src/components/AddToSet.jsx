import { useState } from "react";
import { addCardToSet, createFlashcardSet } from "../api/flashcardSets";

const NEW_SET = "__new__";

// "Add to set" menu shown on each flashcard row (US-003). Lists the
// user's sets, plus "+ New set…" to create one and add the card to it
// in one go. `sets` and `onSetCreated` come from the parent page so
// every row shares one list.
export default function AddToSet({ flashcardId, sets, onSetCreated }) {
  const [choice, setChoice] = useState("");
  const [newName, setNewName] = useState("");
  const [busy, setBusy] = useState(false);
  const [message, setMessage] = useState(null);
  const [error, setError] = useState(null);

  async function add(set) {
    setBusy(true);
    setError(null);
    setMessage(null);
    try {
      await addCardToSet(set.id, flashcardId);
      setMessage(`Added to ${set.name}`);
      setChoice("");
    } catch (err) {
      setError(err.message);
    } finally {
      setBusy(false);
    }
  }

  function handleSelect(event) {
    const value = event.target.value;
    setChoice(value);
    if (value && value !== NEW_SET) {
      const set = sets.find((s) => String(s.id) === value);
      if (set) add(set);
    }
  }

  async function handleCreate(event) {
    event.preventDefault();
    const name = newName.trim();
    if (!name) return;
    setBusy(true);
    setError(null);
    try {
      const created = await createFlashcardSet(name);
      onSetCreated(created);
      setNewName("");
      await add(created);
    } catch (err) {
      setError(err.message);
      setBusy(false);
    }
  }

  return (
    <div style={{ display: "flex", flexDirection: "column", gap: 4, minWidth: 150 }}>
      <select
        value={choice}
        onChange={handleSelect}
        disabled={busy}
        aria-label="Add this flashcard to a set"
        style={controlStyle}
      >
        <option value="">Add to set…</option>
        {sets.map((set) => (
          <option key={set.id} value={set.id}>
            {set.name}
          </option>
        ))}
        <option value={NEW_SET}>+ New set…</option>
      </select>

      {choice === NEW_SET && (
        <form onSubmit={handleCreate} style={{ display: "flex", gap: 4 }}>
          <input
            type="text"
            value={newName}
            onChange={(event) => setNewName(event.target.value)}
            placeholder="Set name"
            maxLength={100}
            autoFocus
            style={{ ...controlStyle, flex: 1, minWidth: 0 }}
          />
          <button type="submit" disabled={busy || !newName.trim()} style={smallButtonStyle}>
            Add
          </button>
        </form>
      )}

      {message && <span style={{ fontSize: 12, color: "var(--accent)" }}>{message}</span>}
      {error && <span style={{ fontSize: 12, color: "#9c3b2c" }}>{error}</span>}
    </div>
  );
}

const controlStyle = {
  padding: "4px 6px",
  fontSize: 13,
  borderRadius: 6,
  border: "1px solid var(--border)",
  background: "transparent",
  color: "inherit",
};

const smallButtonStyle = {
  padding: "4px 10px",
  fontSize: 13,
  fontWeight: 600,
  border: "none",
  borderRadius: 6,
  background: "var(--accent)",
  color: "#fff",
  cursor: "pointer",
};
