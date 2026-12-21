# Worked Example: Hybrid Human-Agent Release Delivery Plan

## 1. Release Scope & Task DAG (`delivery_graph.json`)

The graph below is a PM-owned planning input. The executable `coordination-plan.json` phase graph is published by Agent Coordinator, and `action-boundaries.yaml` governs approval/denial for any dispatch. The three-point estimates below are supplied planning estimates, not live telemetry.

```json
{
  "initiative": "multi-tenant-invoice-agent-v2",
  "budget_usd": 120.0,
  "spent_usd": 68.5,
  "tasks": [
    {
      "id": "T1-schema",
      "owner": "technical-architect",
      "optimistic": 1.0,
      "most_likely": 1.5,
      "pessimistic": 3.0,
      "depends_on": [],
      "write_scope": "contracts/schemas/**"
    },
    {
      "id": "T2-backend",
      "owner": "backend-developer",
      "optimistic": 2.0,
      "most_likely": 3.0,
      "pessimistic": 6.0,
      "depends_on": ["T1-schema"],
      "write_scope": "internal/invoice/**"
    },
    {
      "id": "T3-eval-ui",
      "owner": "frontend-developer",
      "optimistic": 1.5,
      "most_likely": 2.5,
      "pessimistic": 4.0,
      "depends_on": ["T1-schema"],
      "write_scope": "web/src/evals/**"
    },
    {
      "id": "T4-qa-gate",
      "owner": "qa-engineer",
      "optimistic": 1.0,
      "most_likely": 1.5,
      "pessimistic": 3.5,
      "depends_on": ["T2-backend", "T3-eval-ui"],
      "write_scope": "tests/e2e/**"
    }
  ]
}
```

## 2. Forecast & Gate Command

Run:
`python3 scripts/forecast_delivery.py --input delivery_graph.json --check-dag --iterations 10000 --seed 42`

Representative results:
- **Validation**: task shape, unique IDs, dependency types, and acyclicity pass; topological order is `["T1-schema", "T2-backend", "T3-eval-ui", "T4-qa-gate"]`.
- **Write scopes**: the parallel branches after `T1-schema` use disjoint relative globs (`internal/invoice/**`, `web/src/evals/**`, `tests/e2e/**`); no overlap is reported.
- **Critical Path**: `T1-schema -> T2-backend -> T4-qa-gate` (`T3-eval-ui` has positive float).
- **Monte Carlo PERT Confidence** (from the supplied estimates): commit the launch milestone at **$P_{85}$** (default committed tier) rather than $P_{50}$ (~`8.2` days vs `6.5` days deterministic sum).
- **FinOps Check**: `$68.50 / $120.00 = 57.1%` (`OK` — below the default `60%` warning threshold; thresholds are configurable and require a named measurement source/owner).
- **GIST, HITL & Provenance**: churn (default trigger `>8%` over 14 days), duplication (default ceiling `>15%`), dwell (default median `<=4h`), and heartbeats (default `15/30min`) are tracked against configured values with owners and telemetry fallbacks. Approval gates follow `action-boundaries.yaml`; commit provenance trailers are recorded only where repository/CI policy supports them.
- **Plan ownership**: PM updates the human-facing plan/status and forecast inputs; Agent Coordinator owns and publishes the executable coordination graph.
