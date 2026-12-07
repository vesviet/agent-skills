---
description: Autonomous delivery workflow executing spec-driven development in a four-gate loop per slice with failure handling and parallel review trigger at completion.
---

## Auto-Delivery Workflow

Use this workflow for autonomous execution of spec-driven development slices with enforced gates, failure handling, and parallel specialist review at GA.

### Prerequisites

- Valid frozen `SPEC.md` from `spec-driven-development` workflow (Phase 1 complete)
- `CONSTRAINTS.md` present with tech stack, patterns, budgets, compliance gates
- Feature flag infrastructure (OpenFeature SDK) available for phased rollout
- Isolated sandbox execution environment (container or MicroVM) available
- Repository baseline tests passing

### Workflow Steps

#### 1. Plan Generation

Role: **Task Planner**

Use skill: `plan-technical-delivery`

Generate autonomous execution plan from frozen spec:

- Decompose `SPEC.md` and `technical-delivery-plan.md` into ordered slices.
- Each slice: single capability, atomic acceptance, independent deployability.
- Define slice entry/exit criteria, feature flag keys, rollback triggers.
- Emit `coordination-plan.json` referencing `core/contracts/schemas/coordination-plan.json` with `status=planned`.

#### 2. Autonomous Execution Loop (Per Slice)

Role: **Backend Developer**, **Frontend Developer**, **QA Engineer**

Use skill: `incremental-implementation`
Use skill: `write-tests`
Use skill: `agent-quality-gate`

Execute four mandatory gates per slice in sequence:

**Gate 1: Spec Freeze**
- Slice spec derived from parent `SPEC.md` — no new requirements.
- Interface contracts (`api-contract-spec.json`) frozen for slice scope.
- Human approval waived for slices ≤ Medium impact; required for High/Critical.

**Gate 2: Red Test**
- Author failing tests for slice acceptance criteria (`write-tests`).
- Property-based tests for algorithmic boundaries.
- Verify all new assertions FAIL cleanly (Red Gate).
- Emit `test-report.json` with `stage=red`.

**Gate 3: Green Implementation**
- Minimal implementation to pass Red tests (`incremental-implementation`).
- Anti-vibe-slop: no redundant wrappers, unneeded dependencies, hallucinated workarounds.
- Safe refactoring under green tests.
- Contract immutability: no schema changes to accommodate shortcuts.
- Emit `implementation-result.json` with `stage=green`.

**Gate 4: Mutation + Blast Radius**
- Run full suite in isolated sandbox (`agent-quality-gate`).
- Mutation testing: enforce ≥ 75% kill rate on slice business logic.
- Blast radius verification: impact bounded within slice `failure_domains`.
- Emit `test-report.json` with `stage=mutation`, `mutation_score`, `blast_radius_ok`.

#### 3. Failure Handling

Role: **Technical Lead**, **QA Engineer**

Use skill: `agent-quality-gate`
Use skill: `troubleshoot-service`

Autonomous pause and remediation on gate failures:

| Failure Point | Action |
|---------------|--------|
| Red test authoring fails | Retry with clarified acceptance; escalate to human after 2 retries |
| Green implementation stalls | Revert to last green, re-slice with smaller scope, retry |
| Mutation score < 75% | Block; generate missing assertions for surviving mutants; re-run |
| Blast radius exceeded | Auto-revert slice, emit `incident-report.json`, escalate to human |
| Sandbox environment error | Retry with fresh environment; escalate after 2 retries |

All failures emit `a2a-task-status.json` with `state=failed` and `failure_reason`.

#### 4. Completion and Parallel Review Trigger

Role: **Agent Coordinator**

Use skill: `agent-delegation`

On all slices GA (feature flags at 100%, mutation ≥ 75%, blast radius bounded):

- Emit final `coordination-plan.json` with `status=completed`, aggregated `test-report.json`.
- Dispatch parallel review personas via `a2a-task.json` (see `feature-delivery` Step 6):
  - @code-reviewer (`@reviewer`) → `code-review-finding.json`
  - @security-auditor (`@security-engineer`) → `security-audit.json`
  - @test-engineer (`@sdet` / `@qa-engineer`) → `test-report.json`
  - @web-performance-auditor (`@frontend-developer`) → `performance-audit.json`
  - @accessibility-auditor (`@frontend-developer`) → `compliance-report.json`
- Coordinator merges findings → `coordination-plan.json` with status=approved or rejected.
- If approved: emit `pull-request-spec.json` for merge.

### Checklist

- [ ] Frozen `SPEC.md` and `CONSTRAINTS.md` validated as prerequisites
- [ ] `coordination-plan.json` emitted with slice decomposition
- [ ] Each slice executes four gates in order: Spec Freeze → Red → Green → Mutation+Blast
- [ ] Mutation kill rate ≥ 75% enforced per slice
- [ ] Blast radius verified within declared failure domains per slice
- [ ] Failure handling triggers autonomous pause with structured `a2a-task-status.json`
- [ ] Final `coordination-plan.json` emitted with `status=completed`
- [ ] Parallel review personas dispatched with identical context package
- [ ] Coordinator merges findings, records decision in `coordination-plan.json`
- [ ] `pull-request-spec.json` assembled on approval

### Related Workflows

- [spec-driven-development](spec-driven-development.md)
- [feature-delivery](feature-delivery.md)
- [qa-validation](qa-validation.md)
- [agent-a2a-delegation](agent-a2a-delegation.md)

### Related Skills

- **plan-technical-delivery**: Decompose specs into ordered autonomous slices
- **incremental-implementation**: Deliver verified increments with Red-Green TDD and mutation gates
- **write-tests**: Author independent Red tests and property-based verification suites
- **agent-quality-gate**: Execute test suites and mutation testing within isolated sandboxes
- **agent-delegation**: Fan out parallel A2A tasks and merge structured artifacts
- **troubleshoot-service**: Diagnose and remediate autonomous execution failures

### Failure Modes

| **Name** | Description |
|----------|-------------|
| **Slice scope creep** | Slice accumulates requirements beyond frozen spec. **Mitigation:** Gate 1 enforces spec freeze; any addition requires new slice. |
| **Red test tautology** | Tests written to pass implementation rather than verify spec. **Mitigation:** Gate 2 requires test failure proof before Gate 3. |
| **Mutation gaming** | Dummy assertions added to inflate kill rate. **Mitigation:** Gate 4 reviews surviving mutants for semantic relevance. |
| **Blast radius underreporting** | Downstream impact not captured in slice failure domains. **Mitigation:** Automated dependency graph analysis in Gate 4. |
| **Autonomous loop runaway** | Repeated retries without convergence. **Mitigation:** Max 2 retries per gate, then human escalation via `incident-report.json`. |
| **Review persona deadlock** | Personas disagree without resolution path. **Mitigation:** Coordinator uses evidence-weighted merge; Blocking veto requires artifact proof. |

### Output Contracts

When this workflow produces structured handoffs, emit:

- **`contracts/schemas/coordination-plan.json`** — Slice plan, execution status, aggregated results, review decision.
- **`contracts/schemas/test-report.json`** — Per-slice execution proof, mutation scores, blast radius verification.
- **`contracts/schemas/implementation-result.json`** — Per-slice implementation evidence.
- **`contracts/schemas/a2a-task-status.json`** — Gate failure status with structured failure reasons.
- **`contracts/schemas/incident-report.json`** — Escalation artifacts for blast radius exceedance or runaway loops.
- **`contracts/schemas/pull-request-spec.json`** — Complete PR specification on approved completion.
- **`contracts/schemas/code-review-finding.json`** — From @code-reviewer persona.
- **`contracts/schemas/security-audit.json`** — From @security-auditor persona.
- **`contracts/schemas/performance-audit.json`** — From @web-performance-auditor persona.
- **`contracts/schemas/compliance-report.json`** — From @accessibility-auditor persona.

### Security Guardrails (OWASP ASI)

- **ASI01 Goal Hijacking**: Spec freeze per slice prevents prompt injection from expanding scope mid-execution.
- **ASI04 Supply Chain Abuse**: All dependencies introduced in slices undergo reachability checks before sandbox execution.
- **ASI05 Unexpected Execution**: All gates execute in ephemeral sandbox tiers; no uncontained host execution permitted.
- **ASI09 Human-Agent Trust Exploitation**: Mathematical proof (mutation scores, blast radius bounds) required for each gate; claims without artifacts rejected.
