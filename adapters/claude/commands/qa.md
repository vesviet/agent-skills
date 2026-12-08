---
description: Run end-to-end functional QA, visual anti-slop finish gate, and runtime verification
---

# End-to-End QA & Visual Gate

Execute stateful QA and UI finish verification:

1. Adopt `@qa` (`qa-engineer`) and load `anti-ui-slop-finish-gate` + `playwright-evidence-qa` for UI surfaces.
2. Verify live stateful behavior, DOM invariants, console cleanliness, and 100% interaction state coverage (`default`, `hover`, `focus`, `active`, `disabled`, `loading`, `error`, `empty`).
3. Apply visual critique (`polish`, `bolder`, `critique`, `audit`) and capture before/after screenshot evidence when UI files change.
4. Record verification proof before running `/ship`.
