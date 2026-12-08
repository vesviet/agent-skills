---
name: manage-project-delivery
description: Plan human-agent delivery via Kahn DAG checks, CPM scheduling, Monte Carlo P85 confidence, Token FinOps circuit breakers, and HITL dwell-time SLAs. Use when governing multi-agent milestones and budgets.
version: 1.0.0
allowed-tools: [read_file, write_file, edit_file, create_file, search_code, run_tests, run_linter]
---

# Manage Project Delivery

Use this skill as the Project Manager / Human-Agent Orchestration Lead operating system to replace single-point date guesses with probabilistic forecasting, validate acyclic multi-agent execution graphs, enforce Token FinOps circuit breakers, and contain GIST debt.

## When to Use

- coordinating cross-team releases across blended human engineers and autonomous agents
- validating task dependency graphs (Kahn's DAG check) and computing Critical Path float
- generating Monte Carlo $P_{50}/P_{85}/P_{95}$ delivery confidence bands from three-point PERT estimates
- enforcing per-initiative Token FinOps budget envelopes and Cost-Per-Task tracking
- designing 4-Tier HITL approval queues with $\le 4\text{h}$ dwell-time SLAs and GIST debt ceilings

## Core Rules

- **Acyclic DAGs & Workspace Isolation**: validate every task graph via Kahn's algorithm ($O(V+E)$); fail closed on cycles and prohibit overlapping parallel `write_scope` globs
- **Probabilistic P85 Commitments**: replace single-point dates with 3-point PERT (`O`, `M`, `P`) Monte Carlo simulations ($N=10,000$); commit externally at $P_{85}$ minimum
- **Token FinOps Circuit Breakers**: enforce explicit dollar/token budgets — warn at $60\%$, alert at $75\%$, hard-halt at $100\%$ pending human re-scoping; monitor prompt cache hit ratio ($>60\%$) and Cost-Per-Task
- **4-Tier HITL Gating & Dwell-Time Defense**: leave read-only Tier 1 autonomous to avoid permission fatigue; gate Tier 3/4 writes/deploys while keeping median human review dwell $\le 4\text{ hours}$
- **GIST Debt & Commit Provenance**: enforce Specification-Driven Development (contract schemas locked before code), pause features if 14-day AI churn $> 8\%$ or duplication $> 15\%$, and tag agent-authored commit trailers
- **EU AI Act Milestone Alignment**: treat Article 50 transparency & GPAI duties (live Aug 2026) as hard pre-release gates; track Annex III (Dec 2027) readiness separately
- Full math, FinOps PromQL, and compliance tables: [`references/probabilistic-delivery-and-finops.md`](references/probabilistic-delivery-and-finops.md)

## Suggested Process

### 1. Model Task Graph & Validate DAG + Write Scopes
Express workstreams with `optimistic`, `most_likely`, `pessimistic` days, dependencies, and parallel `write_scope` boundaries (see `examples/hybrid-release-delivery-plan.md`).

### 2. Run Kahn Cycle Check, CPM & Monte Carlo Forecast
Execute `python3 scripts/forecast_delivery.py --input plan.json --check-dag --iterations 10000` to verify acyclicity, compute Critical Path float, emit $P_{50}/P_{85}/P_{95}$, and verify budget status.

### 3. Lock FinOps Ceilings, HITL Tiers & AI Risk Register
Populate `contracts/schemas/coordination-plan.json` and `contracts/schemas/ai-risk-register.json` with Cost-Per-Task limits, 4-Tier HITL owners, and EU AI Act gate dates.

### 4. Monitor Heartbeats, GIST Churn & Re-Forecast
Track subagent progress heartbeats ($\le 15\text{m}$), review dwell ($\le 4\text{h}$), and 14-day code churn ($\le 8\%$); re-run `forecast_delivery.py` whenever scope or blast radius shifts.

## Red Flags


- **Leadership needs a single exact launch date, so ignore PERT variance and P85 buffers** — Point dates collapse on stochastic rework/eval loops
- **Put every small agent file edit behind manual approval just to be safe** — Gate fatigue causes rubber-stamping
- **Let the agents keep retrying overnight until the integration suite passes** — Unbounded retry loops cause invoice shock
- **Two agents editing different files in the same package directory is fine without checks** — Shared barrel files and test fixtures collide


## Checklist

- [ ] Multi-agent plan passes `forecast_delivery.py --check-dag` with 0 cycles
- [ ] Parallel tasks enforce strictly disjoint `write_scope` partitions
- [ ] Commitments reflect Monte Carlo $P_{85}$ confidence band (not raw sum of optimistic estimates)
- [ ] Token FinOps envelope configures 60% warn, 75% alert, and 100% hard halt
- [ ] 4-Tier HITL gates eliminate low-risk gate spam while holding median dwell $\le 4\text{h}$
- [ ] GIST thresholds ($\le 8\%$ 14d churn, $\le 15\%$ AST dup) and commit provenance trailers verified
- [ ] `coordination-plan.json` and `ai-risk-register.json` validated cleanly

## Output Contracts

- **`contracts/schemas/coordination-plan.json`** — topologically ordered DAG phase graph, disjoint write scopes, checkpoints, and rollback SLAs
- **`contracts/schemas/ai-risk-register.json`** — project AI risks, FinOps thresholds, GIST debt triggers, and EU AI Act milestone gates

## Common Rationalizations


| Rationalization Thought | Reality |
|---|---|
| "Leadership needs a single exact launch date, so ignore PERT variance and P85 buffers." | Point dates collapse on stochastic rework/eval loops; run `forecast_delivery.py` and commit at $P_{85}$. |
| "Put every small agent file edit behind manual approval just to be safe." | Gate fatigue causes rubber-stamping; restrict blocking HITL to Tier 3/4 and auto-run Tier 1/2 reads & local checks. |
| "Let the agents keep retrying overnight until the integration suite passes." | Unbounded retry loops cause invoice shock; enforce 60%/75%/100% Token FinOps circuit breakers in CI/orchestrator. |
| "Two agents editing different files in the same package directory is fine without checks." | Shared barrel files and test fixtures collide; verify parallel `write_scope` disjointness and DAG acyclicity first. |


## Failure Modes

- **Cyclic dependency stall**: circular prerequisite (`A -> B -> A`) deadlocks swarm dispatch. Mitigation: `forecast_delivery.py --check-dag` fails closed (exit 1).
- **Phantom velocity**: high LOC shipped while 14d churn exceeds 8%. Mitigation: halt new feature slices for immediate refactoring.
- **Unmonitored subagent hang**: hung task consumes wall-clock budget. Mitigation: enforce 15-min heartbeat check and 30-min stall escalation.

## Security Guardrails (OWASP ASI)

- **ASI02 Tool Misuse & Excessive Agency**: enforce bounded token caps and isolate parallel execution sandboxes.
- **ASI07 Inter-Agent Communication**: verify predecessor contracts (`feature-ticket.json`, `technical-delivery-plan.json`) before unlocking downstream phases.
- **ASI08 Cascading Failures**: halt downstream fanout automatically on 100% FinOps breach or cyclic DAG detection.

## Related Skills

- **agent-graph-orchestration**: map multi-phase deliverables onto A2A execution graphs
- **agent-observability**: ingest trace spans, token counts, and dwell latency telemetry
- **manage-product-backlog**: align sprint backlog slices and 70/30 hygiene budget with delivery capacity
- **plan-technical-delivery**: consume engineering slice specs and P10/P50/P90 bounds from Technical Lead
- **meeting-review**: run structured trade-off and replan reviews when $P_{85}$ slips