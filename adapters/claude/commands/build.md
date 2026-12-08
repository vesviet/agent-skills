---
description: Implement the approved plan slice-by-slice using strict TDD and repo code quality rules
---

# Build Implementation

Execute disciplined engineering implementation:

1. Adopt `@backend` / `@frontend` / `@system-engineer` matching the active slice, enforcing `core/rules/code.md`.
2. Write the failing test first (Red) before adding implementation code (Green), then refactor cleanly.
3. Keep changes scoped to planned files, preserve existing docstrings/comments, and enforce policy boundaries via `core/scripts/hooks/check-policy.py`.
4. After each slice, run targeted linters/tests before proceeding to `/test`.
