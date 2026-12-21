---
name: manage-project-delivery
description: Plan human-agent schedules via Kahn DAGs, CPM, Monte Carlo P85, Token FinOps breakers, and HITL SLAs. Use when tracking project timelines; not code slicing.
version: 1.0.0
allowed-tools: [read_file, write_file, edit_file, create_file, search_code, run_tests, run_linter]
---

# Manage Project Delivery

Use this skill as the Project Manager / Human-Agent Orchestration Lead operating system to turn supplied estimates into probabilistic forecasts, validate planning DAGs, track configurable FinOps/HITL/debt thresholds, and keep delivery artifacts inside PM ownership.

## Ownership & Policy Boundaries

- **Human-facing plan & status (PM-owned)**: PM authors the delivery plan, milestones, status reports, risk/blocker log, and forecast input drafts. The executable `coordination-plan.json` graph is owned and published by Agent Coordinator; PM may draft inputs or evidence, not the A2A graph.
- **Delegation routing**: PM prepares scoped delegation requests (objective, inputs, success criteria). Dispatch requires Agent Coordinator or the route approved by `action-boundaries.yaml`; do not claim unapproved delegation.
- **Policy authority**: `action-boundaries.yaml` and the role's Decision Boundaries are authoritative over this skill's `allowed-tools`. PM creates/writes planning artifacts but does not modify source code, deploy, or mutate shared infrastructure. GPU FinOps work is coordination only (budgets, owners, cadence), not implementation.
- **Thresholds are defaults**: token envelope, HITL dwell, churn, duplication, buffer, heartbeat, and cache targets below are configurable default examples. For each, record the configured value, measurement method/source, named owner, measurement window, and fallback when telemetry is unavailable.

## When to Use

- coordinating cross-team releases across blended human engineers and autonomous agents
- validating task dependency graphs (Kahn's DAG check + write-scope isolation) and computing Critical Path float
- generating Monte Carlo $P_{50}/P_{85}/P_{95}$ delivery confidence bands from supplied three-point PERT estimates
- tracking per-initiative Token FinOps budget envelopes and Cost-Per-Task economics
- designing approval queues and reporting GIST debt metrics against configured thresholds

## Core Rules

- **Acyclic DAGs & Workspace Isolation**: validate every planning task list via Kahn's algorithm ($O(V+E)$); fail closed on malformed tasks, duplicate IDs, invalid or unknown dependencies, cycles, and overlapping parallel `write_scope` globs. Scope checks use portable relative globs (case-sensitive; no symlink, `.gitignore`, or submodule awareness) — where scopes are omitted or those factors could hide a collision, record a manual isolation check with owner and fallback.
- **Estimate-Driven Probabilistic Commitments**: run Monte Carlo PERT from supplied `optimistic`/`most_likely`/`pessimistic` estimates unless a connected Git/CI or agent telemetry pipeline exists; record input provenance and assumptions. Commit externally at $P_{85}$ (default confidence band) rather than single-point dates.
- **Token FinOps Circuit Breakers (defaults)**: warn at $60\%$, alert at $75\%$, hard-halt at $100\%$ pending human re-scoping; prompt cache efficiency target is $>60\%$. Mark these as configurable defaults; obtain spend/cache evidence from provider billing, gateway ledger, or trace aggregation, and use manual checkpoints when telemetry is unavailable.
- **HITL Approval & Dwell (default)**: align gates to `action-boundaries.yaml` tiers; keep read-only work gate-free to avoid permission fatigue, and keep blocking-review median dwell at $\le 4$ hours by default. Measure from approval-request creation to human action, name an owner, and fall back to manual queue review when analytics are absent.
- **GIST Debt & Commit Provenance**: lock Specification-Driven Development (SDD) contract schemas before implementation; default 14-day churn trigger is $> 8\%$ (deleted / (added + deleted)) and default duplication ceiling is $> 15\%$. Record measurement source/window and owner; pause features only under the configured trigger, with a scheduled review fallback if automation is missing. Record commit provenance only where repository/CI policy supports it.
- **EU AI Act Milestone Tracking**: treat Article 50 transparency & GPAI duties (live Aug 2026) as hard pre-release gates and track Annex III (Dec 2027) readiness separately; escalate compliance decisions to the compliance/legal owner.
- Full math, PromQL, and compliance tables: [`references/probabilistic-delivery-and-finops.md`](references/probabilistic-delivery-and-finops.md)

## Suggested Process

### 1. Model Task Graph & Validate DAG + Write Scopes

Express workstreams with `optimistic`, `most_likely`, `pessimistic` days, `depends_on`, and parallel `write_scope` boundaries (see `examples/hybrid-release-delivery-plan.md`). Keep PM and Coordinator ownership explicit in plan notes.

### 2. Run Kahn Cycle Check, CPM & Monte Carlo Forecast

Execute `python3 scripts/forecast_delivery.py --input plan.json --check-dag --iterations 10000` to verify task shape, unique IDs, dependency types, acyclicity, and parallel write-scope isolation; compute Critical Path float, emit $P_{50}/P_{85}/P_{95}$ estimates from the supplied inputs, and verify budget status.

### 3. Draft Plan Inputs, FinOps Ceilings & Risk Register

Draft delivery-plan inputs, configured FinOps/HITL/GIST thresholds (with source, measurement method, owner, and telemetry fallback), and `contracts/schemas/ai-risk-register.json` tracking fields. Agent Coordinator publishes `contracts/schemas/coordination-plan.json`; PM escalates AI-risk classification/acceptance to the authorized owner.

### 4. Monitor Evidence, Re-Forecast & Escalate

Track subagent progress against the configured heartbeat cadence (default example: alert at 15 min, stall escalation at 30 min), review dwell against the configured target (default example: median $\le 4$ h), and 14-day churn against the configured trigger (default example: $> 8\%$). Re-run `forecast_delivery.py` when scope or blast radius shifts; prepare delegation requests for status synthesis and route dispatch through Agent Coordinator or policy.

## Red Flags


- **Leadership needs a single exact launch date, so ignore PERT variance and P85 buffers** — Point dates collapse on stochastic rework/eval loops
- **Put every small agent file edit behind manual approval just to be safe** — Gate fatigue causes rubber-stamping
- **Let the agents keep retrying overnight until the integration suite passes** — Unbounded retry loops cause invoice shock
- **Two agents editing different files in the same package directory is fine without checks** — Shared barrel files and test fixtures collide


## Checklist

- [ ] Planning task graph passes `forecast_delivery.py` validation with 0 duplicates, 0 cycles, and no parallel `write_scope` overlap (or documented manual fallback)
- [ ] PM-owned human plan/status is separated from the Agent Coordinator-owned `coordination-plan.json` graph
- [ ] Delegation requests are prepared by PM and dispatched only via Agent Coordinator or policy-approved route
- [ ] Commitments reflect Monte Carlo $P_{85}$ from supplied three-point estimates (with provenance) or connected telemetry
- [ ] Token FinOps defaults (60% warn / 75% alert / 100% halt, cache >60%) configured with measurement source, owner, and telemetry fallback
- [ ] Approval gates align to `action-boundaries.yaml`; dwell target (default median $\le 4$h) has measurement method, owner, and fallback
- [ ] GIST defaults (churn trigger $>8\%$ over 14 days; duplication $>15\%$) and commit provenance verified where policy supports it
- [ ] `coordination-plan.json` (Coordinator-owned) and `ai-risk-register.json` validated cleanly; PM did not claim source/deploy implementation

## Output Contracts

- **`contracts/schemas/coordination-plan.json`** — topologically ordered DAG phase graph, token budgets, checkpoints, and rollback SLAs; owned and published by Agent Coordinator. PM may supply draft inputs but does not claim authorship of the executable graph.
- **`contracts/schemas/ai-risk-register.json`** — project AI risks, FinOps thresholds, GIST debt triggers, and EU AI Act milestone gates; PM tracks fields and escalates classification/acceptance decisions.

## Common Rationalizations


| Rationalization Thought | Reality |
|---|---|
| "Leadership needs a single exact launch date, so ignore PERT variance and P85 buffers." | Point dates collapse on stochastic rework/eval loops; run `forecast_delivery.py` from documented three-point estimates and commit at $P_{85}$. |
| "Put every small agent file edit behind manual approval just to be safe." | Gate fatigue causes rubber-stamping; gate only per `action-boundaries.yaml` and keep read-only work gate-free. |
| "Let the agents keep retrying overnight until the integration suite passes." | Unbounded retry loops cause invoice shock; enforce configured 60%/75%/100% FinOps breakers and manual checkpoints when spend telemetry is missing. |
| "Two agents editing different files in the same package directory is fine without checks." | Shared barrel files and test fixtures collide; verify parallel `write_scope` disjointness and DAG acyclicity first. |
| "Send the delegation directly; waiting for the Coordinator is optional." | PM prepares delegation requests only; dispatch requires Agent Coordinator or the policy-approved route in `action-boundaries.yaml`. |


## Failure Modes

- **Cyclic dependency stall**: circular prerequisite (`A -> B -> A`) deadlocks dispatch. Mitigation: `forecast_delivery.py` fails closed (exit 1) on cycles.
- **Malformed or overlapping plan**: duplicate IDs, bad dependency types, non-numeric estimates, or parallel writes to the same glob path. Mitigation: validator rejects the plan before forecasting; record manual isolation checks when scopes are absent.
- **Phantom velocity**: high LOC shipped while 14-day churn exceeds the configured trigger (default 8%). Mitigation: halt new feature slices for a refactoring review using recorded window/source and owner.
- **Unmonitored subagent hang**: hung task consumes wall-clock budget. Mitigation: enforce the configured heartbeat/stall checks (defaults 15/30 min) and fall back to manual status checks.
- **Fabricated telemetry**: claiming live Git/CI signals when only three-point estimates exist. Mitigation: state input provenance and use estimate-driven forecasting.

## Security Guardrails (OWASP ASI)

- **ASI02 Tool Misuse & Excessive Agency**: enforce configured token caps and isolate parallel execution sandboxes; keep PM writes limited to planning artifacts.
- **ASI07 Inter-Agent Communication**: verify predecessor contracts (`feature-ticket.json`, `technical-delivery-plan.json`) before unlocking downstream phases.
- **ASI08 Cascading Failures**: halt downstream fanout on configured FinOps breach or cyclic DAG detection; escalate to Coordinator.

## Related Skills

- **agent-graph-orchestration**: map multi-phase deliverables onto A2A execution graphs (Agent Coordinator-owned)
- **agent-observability**: ingest trace spans, token counts, and dwell latency telemetry
- **manage-product-backlog**: align sprint backlog slices and 70/30 hygiene budget with delivery capacity
- **plan-technical-delivery**: consume engineering slice specs and P10/P50/P90 bounds from Technical Lead
- **meeting-review**: run structured trade-off and replan reviews when $P_{85}$ slips
