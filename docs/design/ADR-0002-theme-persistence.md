# ADR-0002: Store the theme preference on the user account

Owner: Delina Gebrehiwot
Related: US-002
Status: Proposed

## Context
StudyTime already has CSS variables and an operating-system-based dark palette, but users need a selectable appearance that survives refresh and login.

## Decision
Store a validated `theme` field on the user record, with `system` as the default. Add an Alembic migration for existing accounts. Expose the theme in `GET /auth/me` and allow authenticated changes through `PATCH /auth/me/theme`. The React authentication context applies the returned preference through a root data attribute; the sidebar provides a labeled selector. System mode uses the operating system's media query.

## Alternatives
Browser localStorage would avoid a database change but would not synchronize across devices or browsers. A separate preference table would add unnecessary complexity for one field.

## Consequences
The theme follows the authenticated account. The backend requires a database migration and API validation. Theme changes require connectivity, and the frontend needs consistent CSS variables for readable contrast.

## Verification
Run `backend/tests/test_theme.py` and manually check each theme, refresh and re-login. Coordinate the migration order with other feature branches before merge.

AI assistance: ChatGPT helped draft this ADR from the existing code and PM2.4 plan on December 9, 2026. Review against the course agent template before submission.
