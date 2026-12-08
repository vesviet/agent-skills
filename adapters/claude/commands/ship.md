---
description: Assemble grounded PR evidence bundle, verify all quality gates, and prepare clean release handoff
---

# Ship & PR Evidence Gate

Execute pre-ship evidence verification without bypassing confirmation gates:

1. Generate grounded PR proof via `python core/scripts/build-pr-evidence.py --json` (recording exact commit, diff stat, checks, and evidence hashes).
2. Run the full verification suite (`validate-all.py`, linters, unit/integration suites, build) with 100% PASS (exit code 0).
3. Perform final review (`/review`, plus optional Cross-Model 2nd-Opinion Review for high-risk PRs).
4. Present the concise diff summary and verification proof; NEVER commit, push, or tag without explicit user confirmation.
