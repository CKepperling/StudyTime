import { useState } from "react";

// Star toggle for saving a flashcard (US-002). Disabled while the
// request is in flight so a double click can't send two requests.
export default function SaveButton({ saved, onToggle }) {
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState(false);

  async function handleClick() {
    setBusy(true);
    setError(false);
    try {
      await onToggle();
    } catch {
      setError(true);
    } finally {
      setBusy(false);
    }
  }

  return (
    <button
      type="button"
      onClick={handleClick}
      disabled={busy}
      aria-pressed={saved}
      title={error ? "Couldn't update. Try again." : saved ? "Unsave" : "Save"}
      style={{
        border: "none",
        background: "transparent",
        cursor: busy ? "wait" : "pointer",
        fontSize: 18,
        color: error ? "#9c3b2c" : saved ? "#d4a017" : "#9a9a92",
        padding: 0,
      }}
    >
      {saved ? "★" : "☆"}
    </button>
  );
}
