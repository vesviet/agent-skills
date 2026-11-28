#!/usr/bin/env python3
"""Validate project DAGs (Kahn), compute CPM float, run Monte Carlo PERT, and enforce FinOps caps."""

from __future__ import annotations

import argparse
import json
import math
import random
import sys
from collections import deque
from pathlib import Path
from typing import Any


def _pert_sample(rng: random.Random, o: float, m: float, p: float) -> float:
    """Sample bounded PERT distribution mapped via Beta(alpha, beta) over [o, p]."""
    if p <= o:
        return o
    mu = (o + 4.0 * m + p) / 6.0
    alpha = 1.0 + 4.0 * ((mu - o) / (p - o))
    beta = 1.0 + 4.0 * ((p - mu) / (p - o))
    alpha = max(alpha, 0.25)
    beta = max(beta, 0.25)
    return o + rng.betavariate(alpha, beta) * (p - o)


def topological_order(tasks: list[dict[str, Any]]) -> tuple[bool, list[str], list[str]]:
    """Run Kahn's O(V+E) topological sort; fail closed on missing refs or cycles."""
    by_id = {t["id"]: t for t in tasks}
    errors: list[str] = []
    in_deg: dict[str, int] = {t["id"]: 0 for t in tasks}
    adj: dict[str, list[str]] = {t["id"]: [] for t in tasks}

    for t in tasks:
        tid = t["id"]
        for dep in t.get("depends_on") or []:
            if dep not in by_id:
                errors.append(f"Task '{tid}' depends on unknown task '{dep}'")
                continue
            adj[dep].append(tid)
            in_deg[tid] += 1

    if errors:
        return False, [], errors

    q: deque[str] = deque(sorted(tid for tid, deg in in_deg.items() if deg == 0))
    order: list[str] = []
    while q:
        curr = q.popleft()
        order.append(curr)
        for nxt in sorted(adj[curr]):
            in_deg[nxt] -= 1
            if in_deg[nxt] == 0:
                q.append(nxt)

    if len(order) != len(tasks):
        cyclic = sorted(tid for tid in by_id if tid not in set(order))
        errors.append(f"Cyclic dependency detected across tasks: {cyclic}")
        return False, [], errors

    return True, order, []


def check_finops(budget_usd: Any, spent_usd: Any) -> tuple[bool, dict[str, Any]]:
    """Enforce 60% warn, 75% alert, and 100% hard halt Token FinOps thresholds."""
    if budget_usd is None:
        return True, {"status": "UNSPECIFIED", "utilization_pct": None, "halt": False}
    budget = float(budget_usd)
    spent = float(spent_usd or 0.0)
    if budget <= 0:
        return False, {"status": "INVALID_BUDGET", "utilization_pct": 100.0, "halt": True}
    pct = round((spent / budget) * 100.0, 2)
    if pct >= 100.0:
        return False, {"status": "HALT_100_BREACH", "utilization_pct": pct, "halt": True}
    if pct >= 75.0:
        return True, {"status": "ALERT_75", "utilization_pct": pct, "halt": False}
    if pct >= 60.0:
        return True, {"status": "WARN_60", "utilization_pct": pct, "halt": False}
    return True, {"status": "OK", "utilization_pct": pct, "halt": False}


def analyze_delivery_plan(
    payload: dict[str, Any], iterations: int = 10000, seed: int = 42
) -> tuple[bool, dict[str, Any]]:
    """Run DAG validation, CPM float calculation, Monte Carlo PERT, and FinOps check."""
    tasks = payload.get("tasks") or []
    if not isinstance(tasks, list) or len(tasks) == 0:
        return False, {"passed": False, "errors": ["Plan contains no tasks"]}

    ok_dag, order, dag_errors = topological_order(tasks)
    fin_ok, fin_info = check_finops(payload.get("budget_usd"), payload.get("spent_usd"))

    errors = list(dag_errors)
    if not fin_ok:
        errors.append(f"FinOps circuit breaker tripped: {fin_info['status']} ({fin_info['utilization_pct']}%)")

    if not ok_dag:
        return False, {
            "passed": False,
            "acyclic": False,
            "finops": fin_info,
            "errors": errors,
        }

    by_id = {t["id"]: t for t in tasks}
    mu: dict[str, float] = {}
    for t in tasks:
        o = float(t["optimistic"])
        m = float(t["most_likely"])
        p = float(t["pessimistic"])
        if not (0 <= o <= m <= p):
            errors.append(f"Task '{t['id']}' invalid PERT bounds (O={o}, M={m}, P={p})")
            return False, {"passed": False, "acyclic": True, "errors": errors}
        mu[t["id"]] = (o + 4.0 * m + p) / 6.0

    es: dict[str, float] = {}
    ef: dict[str, float] = {}
    for tid in order:
        deps = by_id[tid].get("depends_on") or []
        es[tid] = max((ef[d] for d in deps), default=0.0)
        ef[tid] = es[tid] + mu[tid]

    project_mean = max(ef.values())
    succ: dict[str, list[str]] = {t["id"]: [] for t in tasks}
    for t in tasks:
        for d in t.get("depends_on") or []:
            succ[d].append(t["id"])

    ls: dict[str, float] = {}
    lf: dict[str, float] = {}
    for tid in reversed(order):
        lf[tid] = min((ls[s] for s in succ[tid]), default=project_mean)
        ls[tid] = lf[tid] - mu[tid]

    critical_path = [tid for tid in order if abs(ls[tid] - es[tid]) < 1e-6]

    rng = random.Random(seed)
    totals: list[float] = []
    for _ in range(iterations):
        run_ef: dict[str, float] = {}
        for tid in order:
            t = by_id[tid]
            dur = _pert_sample(rng, float(t["optimistic"]), float(t["most_likely"]), float(t["pessimistic"]))
            start = max((run_ef[d] for d in (t.get("depends_on") or [])), default=0.0)
            run_ef[tid] = start + dur
        totals.append(max(run_ef.values()))
    totals.sort()

    def quantile(q: float) -> float:
        idx = min(len(totals) - 1, max(0, math.ceil(q * len(totals)) - 1))
        return round(totals[idx], 2)

    passed = len(errors) == 0
    return passed, {
        "passed": passed,
        "acyclic": True,
        "topological_order": order,
        "critical_path": critical_path,
        "cpm_expected_duration": round(project_mean, 2),
        "monte_carlo_iterations": iterations,
        "percentiles": {
            "P50": quantile(0.50),
            "P85": quantile(0.85),
            "P95": quantile(0.95),
        },
        "finops": fin_info,
        "errors": errors,
    }


def run_self_test() -> int:
    """Verify DAG pass, CPM/Monte Carlo quantiles, cycle detection, and FinOps halt."""
    acyclic_plan = {
        "budget_usd": 100.0,
        "spent_usd": 45.0,
        "tasks": [
            {"id": "A", "optimistic": 1, "most_likely": 2, "pessimistic": 4, "depends_on": []},
            {"id": "B", "optimistic": 2, "most_likely": 3, "pessimistic": 7, "depends_on": ["A"]},
            {"id": "C", "optimistic": 1, "most_likely": 1, "pessimistic": 2, "depends_on": ["A"]},
            {"id": "D", "optimistic": 1, "most_likely": 2, "pessimistic": 4, "depends_on": ["B", "C"]},
        ],
    }
    ok, rep = analyze_delivery_plan(acyclic_plan, iterations=2000, seed=42)
    assert ok and rep["acyclic"]
    assert rep["critical_path"] == ["A", "B", "D"], f"Unexpected critical path: {rep['critical_path']}"
    assert rep["percentiles"]["P50"] <= rep["percentiles"]["P85"] <= rep["percentiles"]["P95"]
    assert rep["finops"]["status"] == "OK"

    cyclic_plan = {
        "budget_usd": 100.0,
        "spent_usd": 10.0,
        "tasks": [
            {"id": "X", "optimistic": 1, "most_likely": 1, "pessimistic": 2, "depends_on": ["Y"]},
            {"id": "Y", "optimistic": 1, "most_likely": 1, "pessimistic": 2, "depends_on": ["X"]},
        ],
    }
    ok_cyc, rep_cyc = analyze_delivery_plan(cyclic_plan, iterations=200, seed=42)
    assert not ok_cyc and not rep_cyc["acyclic"], "Cycle detection failed to reject cycle"

    over_budget_plan = {
        "budget_usd": 100.0,
        "spent_usd": 105.0,
        "tasks": [{"id": "Z", "optimistic": 1, "most_likely": 1, "pessimistic": 1, "depends_on": []}],
    }
    ok_fin, rep_fin = analyze_delivery_plan(over_budget_plan, iterations=200, seed=42)
    assert not ok_fin and rep_fin["finops"]["halt"], "FinOps 100% halt failed"

    print("forecast_delivery.py --self-test PASSED (DAG Kahn, CPM, PERT P85, and FinOps halt)")
    return 0


def main() -> int:
    parser = argparse.ArgumentParser(description="Validate DAG & Monte Carlo PERT delivery forecast.")
    parser.add_argument("--input", type=Path, help="Path to delivery graph JSON file")
    parser.add_argument("--check-dag", action="store_true", help="Also run Kahn DAG cycle check")
    parser.add_argument("--iterations", type=int, default=10000, help="Monte Carlo iterations")
    parser.add_argument("--seed", type=int, default=42, help="Deterministic RNG seed")
    parser.add_argument("--self-test", action="store_true", help="Run internal self-tests")
    args = parser.parse_args()

    if args.self_test:
        return run_self_test()

    if not args.input:
        parser.error("Provide --input <file.json> or --self-test")

    payload = json.loads(args.input.read_text(encoding="utf-8"))
    passed, report = analyze_delivery_plan(payload, iterations=args.iterations, seed=args.seed)
    print(json.dumps(report, indent=2))
    return 0 if passed else 1


if __name__ == "__main__":
    sys.exit(main())
