import { NavLink, Outlet } from "react-router-dom";
import { useAuth } from "../context/useAuth";
import ThemeSelector from "./ThemeSelector";

export default function Layout() {
  const { user, logout } = useAuth();

  return (
    <div style={{ display: "flex", minHeight: "100vh" }}>
      <aside
        style={{
          width: 220,
          flexShrink: 0,
          borderRight: "1px solid var(--border)",
          padding: "24px 16px",
          boxSizing: "border-box",
          display: "flex",
          flexDirection: "column",
        }}
      >
        <div style={{ fontWeight: 700, fontSize: 20, marginBottom: 28 }}>
          StudyTime
        </div>
        <nav style={{ display: "flex", flexDirection: "column", gap: 4 }}>
          <NavLink to="/" style={navLinkStyle}>
            Documents
          </NavLink>
          <NavLink to="/review" style={navLinkStyle}>
            Review queue
          </NavLink>
          <NavLink to="/progress" style={navLinkStyle}>
            Progress
          </NavLink>
        </nav>

        {/* marginTop: auto pushes this to the bottom of the sidebar,
            regardless of how many nav links end up above it. */}
        <div style={{ marginTop: "auto", paddingTop: 24 }}>
          {user && (
            <div
              style={{
                fontSize: 13,
                color: "var(--muted)",
                marginBottom: 8,
                wordBreak: "break-all",
              }}
            >
              {user.email}
            </div>
          )}
          <ThemeSelector />
          <button onClick={logout} style={logoutButtonStyle}>
            Log out
          </button>
        </div>
      </aside>
      <main style={{ flexGrow: 1, padding: "32px 40px", boxSizing: "border-box" }}>
        <Outlet />
      </main>
    </div>
  );
}

function navLinkStyle({ isActive }) {
  return {
    display: "block",
    padding: "10px 12px",
    borderRadius: 8,
    textDecoration: "none",
    color: isActive ? "var(--text-h)" : "var(--text)",
    background: isActive ? "var(--accent-bg)" : "transparent",
    fontWeight: isActive ? 600 : 400,
    fontSize: 14,
  };
}

const logoutButtonStyle = {
  width: "100%",
  padding: "8px 10px",
  fontSize: 13,
  border: "1px solid var(--border)",
  borderRadius: 6,
  background: "transparent",
  cursor: "pointer",
};
