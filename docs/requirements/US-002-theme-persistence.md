# US-002: UI customization and theme persistence

Owner: Delina Gebrehiwot
Related: ADR-0002
Status: Draft, pending verification

## User story
As a student, I want to choose a display theme and have StudyTime remember it so I can study using my preferred appearance without changing it every time I log in.

## Acceptance criteria
- Given I am logged in, when I select Light, Dark or System, then the interface uses that appearance after the preference is saved.
- Given I have saved a theme, when I refresh or log in again, then my selected theme is restored.
- Given I select System, when my operating system appearance changes, then the interface follows that preference.
- Given I submit an unsupported theme, when the server validates it, then it rejects the request without changing my preference.
- Given I am not authenticated, when I try to update the theme, then the request returns 401.

## Verification
Backend: `backend/tests/test_theme.py`. Manually verify the appearance, refresh, logout/login and account isolation in the browser.

AI assistance: ChatGPT helped draft the requirement from the PM2.4 team plan on December 9, 2026. Review against the course agent template before submission.
