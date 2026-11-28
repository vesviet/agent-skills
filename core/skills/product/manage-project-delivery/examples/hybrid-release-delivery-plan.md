# Worked Example: Hybrid Human-Agent Release Delivery Plan

## 1. Release Scope & Task DAG (`delivery_graph.json`)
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

## 2. Deterministic Forecast & Gate Command
Run:
`python3 scripts/forecast_delivery.py --input delivery_graph.json --check-dag --iterations 10000 --seed 42`

Representative results:
- **DAG Cycle Check**: `acyclic = true`, topological order `["T1-schema", "T2-backend", "T3-eval-ui", "T4-qa-gate"]`.
- **Critical Path**: `T1-schema -> T2-backend -> T4-qa-gate` (`T3-eval-ui` has positive float).
- **Monte Carlo PERT Confidence**: Commit launch milestone at **$P_{85}$** rather than $P_{50}$ (~`8.2` days vs `6.5` days deterministic sum).
- **FinOps Check**: `$68.50 / $120.00 = 57.1%` (`OK` — below `60%` warning threshold).
- **GIST & Provenance**: All parallel `write_scope` globs are disjoint (`contracts/schemas/**`, `internal/invoice/**`, `web/src/evals/**`, `tests/e2e/**`), and commit provenance + 4-Tier HITL approvals are enforced before deploy.
