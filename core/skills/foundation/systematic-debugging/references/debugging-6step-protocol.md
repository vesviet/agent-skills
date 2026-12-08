# Systematic Debugging — 6-Step Execution Protocol

Extended reference for [`../SKILL.md`](../SKILL.md).

1. **Step 1 — Observation & Defect Characterization**: capture verbatim stderr/traces/logs/spans, env versions, recent commits, tenancy/DB preconditions, deterministic vs concurrency behavior.
2. **Step 2 — Falsifiable Hypothesis Formulation**: trace backward from failure point, state causal prediction ("If X under state Y, Z violates W via M"), and define disproving checks.
3. **Step 3 — Minimal Deterministic Reproduction (Red)**: write smallest isolated test in Level 0 sandbox confirming exact failure signature without flaky mocks.
4. **Step 4 — Surgical Root-Cause Remediation (Green)**: patch root cause cleanly with zero scope creep, confirm Red -> Green transition, preserve regression test, enforce type/schema invariants.
5. **Step 5 — Verification-Before-Completion Gate Sweep**: IDENTIFY runner -> RUN clean -> READ full stdout/exit 0 -> VERIFY path & negative cases -> run full dependent suite/linter/build and check persistent side effects.
6. **Step 6 — Artifact Emission & Delivery**: record etiology, repro steps, verification logs, and emit machine-readable validation artifacts.
