import { useState } from "react";
import { useAuth } from "../context/useAuth";

export default function ThemeSelector() {
  const { user, updateTheme } = useAuth();
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");

  async function handleChange(event) {
    setBusy(true);
    setError("");
    try {
      await updateTheme(event.target.value);
    } catch {
      setError("Could not save theme. Please try again.");
    } finally {
      setBusy(false);
    }
  }

  return (
    <div style={{ marginBottom: 12, textAlign: "left" }}>
      <label htmlFor="studytime-theme" style={{ display: "block", fontSize: 13 }}>
        Appearance
      </label>
      <select id="studytime-theme" value={user?.theme || "system"}
        onChange={handleChange} disabled={busy} style={{ width: "100%" }}>
        <option value="system">System</option>
        <option value="light">Light</option>
        <option value="dark">Dark</option>
      </select>
      {error && <p role="alert" style={{ fontSize: 12, color: "var(--error)" }}>{error}</p>}
    </div>
  );
}
