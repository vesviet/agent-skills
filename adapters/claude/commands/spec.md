---
description: Elicit requirements, freeze boundaries, and output structured feature-ticket specification before coding
---

# Specify Before Building

Execute requirements elicitation and domain boundary checks:

1. Adopt `@ba` (`business-analyst`) and load `analyze-business-requirements` and `elicit-requirements`.
2. Consult the repository Knowledge Index (`KNOWLEDGE_INDEX.md`) or architecture docs if architectural invariants apply.
3. Explicitly list actors, inputs, state transitions, preserved behavior, failure modes, and acceptance criteria.
4. Emit `feature-ticket.json` conforming to `core/contracts/schemas/feature-ticket.json`.
5. Confirm edge cases and open questions with the user before invoking `/plan`.
