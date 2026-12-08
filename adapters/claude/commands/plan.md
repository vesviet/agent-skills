---
description: Produce a sequenced, dependency-checked implementation plan and technical delivery slices
---

# Plan Implementation

Execute architecture and technical slice planning:

1. Adopt `@lead` (`technical-lead`) or `@architect` (`solution-architect`) and load `plan-technical-delivery` + `system-design`.
2. Verify all contracts (`api-contract-spec.json`, schema migrations) and dependencies affected by `feature-ticket.json`.
3. Break work into small verifiable slices with Red-Green-Refactor checkpoints and explicit blast-radius bounds.
4. Confirm plan approval with the user or planner before invoking `/build`.
