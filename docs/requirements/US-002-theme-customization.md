# US-002: Theme customization and persistence

**Owner:** Delina Gebrehiwot
**Reviewer:** Ryan Cochling
**Issue:** #1
**Related:** ADR-0002
**Status:** Proposed

## Story
As a student, I want to choose how StudyTime looks and have it remember my choice, so that it's comfortable to study in for long sessions and feels like mine.

## Acceptance criteria
1. Given I am logged in, when I open the theme picker in the sidebar, then I can choose **System**, **Light**, **Dark** or at least one color theme.
2. Given I pick a theme, then every page changes to it right away, without a reload.
3. Given I picked a theme, when I close the browser and come back, then the same theme is still applied (persistence).
4. Given I never picked a theme, then the app follows my device's light or dark setting (**System**).
5. Given any theme, then body text and buttons meet WCAG AA contrast (4.5:1 for normal text).
6. Given I log out, then the login page still uses my last theme on that device.

## Tests
Criteria 1 to 4 and 6 are checked by hand in the browser. Contrast for criterion 5 is checked with the browser's accessibility tools for each theme.
