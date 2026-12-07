---
description: Spec-driven development workflow enforcing scope check, human-approved SPEC.md, technical delivery plan, discrete task breakdown, and incremental TDD implementation.
---

## Spec-Driven Development Workflow

Use this workflow for features requiring upfront specification, human approval gates, and verified incremental delivery with test-driven development.

### Prerequisites

- Feature concept or idea documented at high level
- Stakeholder availability for spec review and approval
- Repository baseline tests passing
- Access to `plan-technical-delivery`, `write-tests`, `incremental-implementation` skills

### Workflow Steps

#### 1. Phase 0: Scope Check

Role: **Technical Lead**, **Project Manager**

Use skill: `plan-technical-delivery`

Determine if the feature spans multiple capabilities and requires decomposition:

- Map feature to capability areas (frontend, backend, data, infrastructure, security, observability).
- If ≥ 3 capabilities involved, decompose into child specs with explicit integration contracts.
- Define `impact_tier` (Low/Medium/High/Critical) and `failure_domains`.
- Output: `capability-map.json` referencing `core/contracts/schemas/architecture-options.json`.

#### 2. Phase 1: Specify

Role: **Solution Architect**, **Technical Lead**

Use skill: `plan-technical-delivery`

Author and freeze `SPEC.md` with six core areas:

1. **Problem Statement** — user pain, business value, success metrics.
2. **Functional Requirements** — deterministic acceptance criteria (Given/When/Then).
3. **Interface Contracts** — API schemas (`api-contract-spec.json`), events, data models.
4. **Non-Functional Requirements** — latency, throughput, availability, security, accessibility.
5. **Integration Points** — upstream/downstream dependencies, migration strategy.
6. **Constraints** — `CONSTRAINTS.md` (tech stack, patterns, budgets, compliance gates).

Human approval required: **STOP TURN** — present `SPEC.md` to stakeholders, obtain explicit sign-off. No implementation proceeds without frozen spec.

#### 3. Phase 2: Plan

Role: **Technical Lead**, **Backend Developer**

Use skill: `plan-technical-delivery`

Transform frozen `SPEC.md` into `technical-delivery-plan.md`:

- Milestone gates with entry/exit criteria.
- Dependency-ordered task graph referencing `core/contracts/schemas/technical-delivery-plan.json`.
- Risk register with mitigations (referencing `ai-risk-register.json`).
- Test strategy: unit, integration, contract, property-based, mutation thresholds.
- Blast radius bounds and rollback triggers.

#### 4. Phase 3: Tasks

Role: **Technical Lead**, **QA Engineer**

Use skill: `plan-technical-delivery`

Break plan into discrete, verifiable, dependency-ordered tasks:

- Each task: single owner, clear Done definition, testable acceptance.
- Tasks reference specific `SPEC.md` sections and `technical-delivery-plan.md` milestones.
- Output: `task-breakdown.json` (array of task objects with id, owner, depends_on, acceptance, test_strategy).

#### 5. Phase 4: Implement

Role: **Backend Developer**, **Frontend Developer**, **QA Engineer**

Use skill: `incremental-implementation`
Use skill: `write-tests`

Execute tasks incrementally with Red-Green TDD per task:

- **Red**: Author failing tests for task acceptance criteria (`write-tests`).
- **Green**: Minimal implementation to pass tests (`incremental-implementation`).
- **Refactor**: Safe refactoring under green tests.
- **Gate**: Mutation testing ≥ 75% kill rate per task (`agent-quality-gate`).
- Emit `test-report.json` and `implementation-result.json` per task.
- Integrate completed tasks per dependency order; run full suite before next task.

### Checklist

- [ ] Capability map created and `impact_tier` assigned
- [ ] `SPEC.md` authored with all six core areas complete
- [ ] Human stakeholder sign-off obtained on frozen `SPEC.md`
- [ ] `technical-delivery-plan.md` derived from spec with milestone gates
- [ ] Discrete task breakdown emitted with dependency ordering
- [ ] Each task implemented via Red-Green-Refactor with mutation gate
- [ ] `test-report.json` and `implementation-result.json` collected per task
- [ ] Full integration test suite passes after final task

### Related Workflows

- [feature-delivery](feature-delivery.md)
- [add-new-feature](add-new-feature.md)
- [qa-validation](qa-validation.md)

### Related Skills

- **plan-technical-delivery**: Decompose feature tickets into verifiable milestone gates
- **write-tests**: Author independent Red tests and property-based verification suites
- **incremental-implementation**: Deliver verified increments with Red-Green TDD and mutation gates
- **agent-quality-gate**: Execute test suites and mutation testing within isolated sandboxes

### Failure Modes

| **Name** | Description |
|----------|-------------|
| **Spec drift mid-flight** | Requirements change during implementation without unfreezing spec. **Mitigation:** Immediately halt, return to Phase 1, re-freeze with stakeholder sign-off. |
| **Implementation precedes Red test** | Developer writes code before tests fail, leading to tautological tests. **Mitigation:** Enforce CI check proving test suite failed prior to implementation commits. |
| **Task decomposition too coarse** | Tasks span multiple capabilities, hiding integration risk. **Mitigation:** Require each task to map to single SPEC.md section with atomic acceptance. |
| **Mutation gate bypass** | Low mutation score (<75%) accepted to accelerate delivery. **Mitigation:** Block Phase 4 gate until surviving mutants killed with assertions. |
| **Human approval skipped** | Automated pipeline proceeds without explicit spec sign-off. **Mitigation:** Policy boundary requiring manual confirmation before Phase 3. |

### Output Contracts

When this workflow produces structured handoffs, emit:

- **`contracts/schemas/architecture-options.json`** — Capability map and impact tier assessment.
- **`contracts/schemas/api-contract-spec.json`** — Frozen endpoint or schema definitions from SPEC.md.
- **`contracts/schemas/technical-delivery-plan.json`** — Milestone gates, task graph, risk register.
- **`contracts/schemas/test-report.json`** — Execution proof, sandbox tier, and mutation test scores per task.
- **`contracts/schemas/implementation-result.json`** — Per-task implementation evidence and verification.

### Security Guardrails (OWASP ASI)

- **ASI01 Goal Hijacking**: Spec freeze and human approval gate prevent prompt injection from overriding core requirements.
- **ASI04 Supply Chain Abuse**: All third-party dependencies introduced must undergo vulnerability reachability checks prior to implementation.
- **ASI05 Unexpected Execution**: Code execution and test runs restricted to ephemeral sandbox tiers; no uncontained host execution.
- **ASI09 Human-Agent Trust Exploitation**: Mathematical proof of test execution and mutation scores required; agent claims without artifact evidence rejected.
