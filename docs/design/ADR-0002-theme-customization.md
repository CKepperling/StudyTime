# ADR-0002: Themes with CSS variables, saved in the browser

**Status:** Proposed
**Date:** 2026-12-09
**Owner:** Delina Gebrehiwot
**Reviewer:** Ryan Cochling
**Related:** US-002

## Context
Students want to change how StudyTime looks and keep that choice (US-002, issue #1). The frontend already defines colors as CSS variables in `frontend/src/index.css` (`--bg`, `--text`, `--accent`, `--border` and others), but some components still use hard-coded colors, like the sidebar in `Layout.jsx`.

## Decision
- Each theme is a block of CSS variables on `:root[data-theme="<name>"]` in `index.css`: `light`, `dark` and at least one color theme. **System** sets no attribute and follows `prefers-color-scheme`.
- **Persistence:** a small `ThemeContext` sets `document.documentElement.dataset.theme` and saves the choice in `localStorage` (key `studytime_theme`), then reads it back when the app loads. A theme picker goes in the sidebar.
- Hard-coded colors in components are replaced with the variables, so every page follows the theme.
- There are no backend changes.

## Alternatives considered
- **Save the theme on the user's account:** rejected for now. It needs a new column, a migration and an endpoint, and it only helps across devices. It can be added later by reading the saved value at login.
- **A CSS-in-JS or component library theme system:** rejected. The app already uses plain CSS variables and inline styles, so adding a library just for themes is too big a change.

## Consequences
- **Good:** themes are small, frontend-only and quick to add. The login page works too, since `localStorage` doesn't need a login.
- **Cost:** the theme is saved per browser, not per account. Every component has to use the variables instead of hard-coded colors, or it won't change with the theme.
