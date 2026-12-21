#!/usr/bin/env python3
"""Validate project DAGs (Kahn), compute CPM float, run Monte Carlo PERT, and enforce FinOps caps."""

from __future__ import annotations

import argparse
import json
import math
import random
import sys
from collections import deque
from functools import lru_cache
from pathlib import Path
from typing import Any


REQUIRED_PERT_FIELDS = ("optimistic", "most_likely", "pessimistic")


def _is_finite_number(value: Any) -> bool:
    return (
        isinstance(value, (int, float))
        and not isinstance(value, bool)
        and math.isfinite(float(value))
    )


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


def _normalize_scope_pattern(pattern: str) -> str | None:
    normalized = pattern.strip().replace("\\", "/")
    while normalized.startswith("./"):
        normalized = normalized[2:]
    while "//" in normalized:
        normalized = normalized.replace("//", "/")
    normalized = normalized.rstrip("/")
    if not normalized or normalized.startswith("/"):
        return None
    if len(normalized) >= 2 and normalized[0].isalpha() and normalized[1] == ":":
        return None
    segments = normalized.split("/")
    if any(segment in ("", ".", "..") for segment in segments):
        return None
    return "/".join(segments)


def _parse_write_scopes(task_id: str, raw: Any, errors: list[str]) -> list[str]:
    if raw is None:
        return []
    if isinstance(raw, str):
        items: list[Any] = [raw]
    elif isinstance(raw, list):
        items = raw
    else:
        errors.append(f"Task '{task_id}' write_scope must be a string or list of strings")
        return []

    scopes: list[str] = []
    for item in items:
        if not isinstance(item, str) or not item.strip():
            errors.append(f"Task '{task_id}' write_scope entries must be non-empty strings")
            continue
        normalized = _normalize_scope_pattern(item)
        if normalized is None:
            errors.append(f"Task '{task_id}' has invalid write_scope pattern '{item}'")
        else:
            scopes.append(normalized)
    return scopes


def _parse_glob_segment(pattern: str) -> tuple[tuple[str, Any], ...]:
    tokens: list[tuple[str, Any]] = []
    index = 0
    while index < len(pattern):
        char = pattern[index]
        if char == "*":
            if not tokens or tokens[-1][0] != "star":
                tokens.append(("star", None))
            index += 1
        elif char == "?":
            tokens.append(("any", None))
            index += 1
        elif char == "[":
            end = index + 1
            negated = False
            if end < len(pattern) and pattern[end] == "!":
                negated = True
                end += 1
            content_start = end
            while end < len(pattern) and pattern[end] != "]":
                end += 1
            if end >= len(pattern):
                tokens.append(("lit", char))
                index += 1
                continue
            content = pattern[content_start:end]
            ranges: list[tuple[int, int]] = []
            cursor = 0
            while cursor < len(content):
                if cursor + 2 < len(content) and content[cursor + 1] == "-":
                    low, high = ord(content[cursor]), ord(content[cursor + 2])
                    if low <= high:
                        ranges.append((low, high))
                    cursor += 3
                else:
                    code = ord(content[cursor])
                    ranges.append((code, code))
                    cursor += 1
            tokens.append(("class", (negated, tuple(ranges))))
            index = end + 1
        else:
            tokens.append(("lit", char))
            index += 1
    return tuple(tokens)


def _token_matches(token: tuple[str, Any], char: str) -> bool:
    kind, value = token
    if kind == "lit":
        return char == value
    if kind == "any":
        return True
    if kind == "class":
        negated, ranges = value
        code = ord(char)
        inside = any(low <= code <= high for low, high in ranges)
        return not inside if negated else inside
    return False


def _segment_closure(tokens: tuple[tuple[str, Any], ...], state: int) -> frozenset[int]:
    closure = {state}
    cursor = state
    while cursor < len(tokens) and tokens[cursor][0] == "star":
        cursor += 1
        closure.add(cursor)
    return frozenset(closure)


def _segment_char_next(
    tokens: tuple[tuple[str, Any], ...], state: int, char: str
) -> tuple[int, ...]:
    if state >= len(tokens):
        return ()
    token = tokens[state]
    if token[0] == "star":
        return (state,)
    if _token_matches(token, char):
        return (state + 1,)
    return ()


@lru_cache(maxsize=None)
def _segment_patterns_overlap(pattern_a: str, pattern_b: str) -> bool:
    tokens_a = _parse_glob_segment(pattern_a)
    tokens_b = _parse_glob_segment(pattern_b)
    end_a, end_b = len(tokens_a), len(tokens_b)

    used_chars: set[str] = set()
    for tokens in (tokens_a, tokens_b):
        for kind, value in tokens:
            if kind == "lit":
                used_chars.add(value)
            elif kind == "class":
                for low, high in value[1]:
                    for code in (low, high, low - 1, high + 1):
                        if 0 < code <= 0x10FFFF:
                            used_chars.add(chr(code))

    candidates = {
        chr(code)
        for code in range(32, 127)
        if chr(code) not in ("/", "\\")
    }
    candidates.update(used_chars)
    for fallback_code in (0x10FFFF, 0x10FFFE, 0x2603, 0xE9, 0x7F):
        candidate = chr(fallback_code)
        if candidate not in used_chars:
            candidates.add(candidate)
    candidates.discard("/")
    candidates.discard("\x00")
    candidates.discard("\\")

    start_pairs = {
        (state_a, state_b)
        for state_a in _segment_closure(tokens_a, 0)
        for state_b in _segment_closure(tokens_b, 0)
    }
    visited = set(start_pairs)
    queue: deque[tuple[int, int]] = deque(sorted(start_pairs))
    while queue:
        state_a, state_b = queue.popleft()
        if state_a == end_a and state_b == end_b:
            return True
        for char in candidates:
            next_a = _segment_char_next(tokens_a, state_a, char)
            if not next_a:
                continue
            next_b = _segment_char_next(tokens_b, state_b, char)
            if not next_b:
                continue
            for raw_a in next_a:
                for raw_b in next_b:
                    for closed_a in _segment_closure(tokens_a, raw_a):
                        for closed_b in _segment_closure(tokens_b, raw_b):
                            pair = (closed_a, closed_b)
                            if pair not in visited:
                                visited.add(pair)
                                queue.append(pair)
    return False


def _segment_matches_something(pattern: str) -> bool:
    return _segment_patterns_overlap(pattern, "*")


@lru_cache(maxsize=None)
def _write_scopes_overlap(pattern_a: str, pattern_b: str) -> bool:
    segments_a = tuple(pattern_a.split("/"))
    segments_b = tuple(pattern_b.split("/"))
    memo: dict[tuple[int, int], bool] = {}

    def overlaps(index_a: int, index_b: int) -> bool:
        key = (index_a, index_b)
        if key in memo:
            return memo[key]
        if index_a == len(segments_a) and index_b == len(segments_b):
            result = True
        elif index_a < len(segments_a) and segments_a[index_a] == "**":
            result = overlaps(index_a + 1, index_b)
            if not result and index_b < len(segments_b):
                segment_b = segments_b[index_b]
                if segment_b == "**" or _segment_matches_something(segment_b):
                    result = overlaps(index_a, index_b + 1)
        elif index_b < len(segments_b) and segments_b[index_b] == "**":
            result = overlaps(index_a, index_b + 1)
            if not result and index_a < len(segments_a):
                segment_a = segments_a[index_a]
                if _segment_matches_something(segment_a):
                    result = overlaps(index_a + 1, index_b)
        elif index_a == len(segments_a) or index_b == len(segments_b):
            result = False
        else:
            result = _segment_patterns_overlap(
                segments_a[index_a], segments_b[index_b]
            ) and overlaps(index_a + 1, index_b + 1)
        memo[key] = result
        return result

    return overlaps(0, 0)


def find_parallel_write_scope_overlaps(
    tasks: list[dict[str, Any]], order: list[str], scopes_by_id: dict[str, list[str]]
) -> list[str]:
    """Reject overlapping write_scope globs between unordered (parallel) tasks."""
    by_id = {task["id"]: task for task in tasks}
    ancestors: dict[str, set[str]] = {}
    for task_id in order:
        lineage: set[str] = set()
        for dependency in by_id[task_id].get("depends_on") or []:
            lineage.add(dependency)
            lineage.update(ancestors[dependency])
        ancestors[task_id] = lineage

    errors: list[str] = []
    for index, task_a in enumerate(order):
        for task_b in order[index + 1 :]:
            if task_a in ancestors[task_b] or task_b in ancestors[task_a]:
                continue
            scopes_a = scopes_by_id.get(task_a) or []
            scopes_b = scopes_by_id.get(task_b) or []
            if not scopes_a or not scopes_b:
                continue
            overlap_reported = False
            for pattern_a in scopes_a:
                for pattern_b in scopes_b:
                    if _write_scopes_overlap(pattern_a, pattern_b):
                        errors.append(
                            f"Parallel tasks '{task_a}' and '{task_b}' have overlapping "
                            f"write_scope: '{pattern_a}' overlaps '{pattern_b}'"
                        )
                        overlap_reported = True
                        break
                if overlap_reported:
                    break
    return errors


def validate_delivery_tasks(
    payload: Any,
) -> tuple[list[dict[str, Any]], dict[str, list[str]], list[str]]:
    """Validate plan/task shape, duplicate ids, dependency types, and write scopes."""
    errors: list[str] = []
    if not isinstance(payload, dict):
        return [], {}, ["Plan payload must be a JSON object"]

    raw_tasks = payload.get("tasks")
    if raw_tasks is None or (isinstance(raw_tasks, list) and not raw_tasks):
        return [], {}, ["Plan contains no tasks"]
    if not isinstance(raw_tasks, list):
        return [], {}, ["Plan 'tasks' must be a list of task objects"]

    tasks: list[dict[str, Any]] = []
    scopes_by_id: dict[str, list[str]] = {}
    seen_ids: set[str] = set()
    for index, raw_task in enumerate(raw_tasks):
        if not isinstance(raw_task, dict):
            errors.append(f"Task at index {index} must be an object")
            continue
        task_id = raw_task.get("id")
        if not isinstance(task_id, str) or not task_id.strip():
            errors.append(f"Task at index {index} must have a non-empty string 'id'")
            continue
        if task_id in seen_ids:
            errors.append(f"Duplicate task id '{task_id}'")
            continue
        seen_ids.add(task_id)

        depends_on = raw_task.get("depends_on", [])
        if depends_on is None:
            depends_on = []
        if not isinstance(depends_on, list):
            errors.append(f"Task '{task_id}' depends_on must be a list of task id strings")
        else:
            seen_dependencies: set[str] = set()
            for dependency in depends_on:
                if not isinstance(dependency, str) or not dependency.strip():
                    errors.append(
                        f"Task '{task_id}' depends_on entries must be non-empty strings"
                    )
                elif dependency in seen_dependencies:
                    errors.append(
                        f"Task '{task_id}' has duplicate dependency '{dependency}'"
                    )
                else:
                    seen_dependencies.add(dependency)

        for field in REQUIRED_PERT_FIELDS:
            if field not in raw_task:
                errors.append(f"Task '{task_id}' missing required numeric field '{field}'")
            elif not _is_finite_number(raw_task[field]):
                errors.append(f"Task '{task_id}' field '{field}' must be a finite number")

        scopes_by_id[task_id] = _parse_write_scopes(
            task_id, raw_task.get("write_scope"), errors
        )
        tasks.append(raw_task)

    return tasks, scopes_by_id, errors


def topological_order(tasks: list[dict[str, Any]]) -> tuple[bool, list[str], list[str]]:
    """Run Kahn's O(V+E) topological sort; fail closed on missing refs or cycles."""
    if not isinstance(tasks, list):
        return False, [], ["Tasks must be a list of task objects"]
    errors: list[str] = []
    by_id: dict[str, dict[str, Any]] = {}
    for index, task in enumerate(tasks):
        if not isinstance(task, dict):
            errors.append(f"Task at index {index} must be an object")
            continue
        task_id = task.get("id")
        if not isinstance(task_id, str) or not task_id.strip():
            errors.append(f"Task at index {index} must have a non-empty string 'id'")
            continue
        if task_id in by_id:
            errors.append(f"Duplicate task id '{task_id}'")
            continue
        by_id[task_id] = task
    if errors:
        return False, [], errors

    in_deg: dict[str, int] = {task_id: 0 for task_id in by_id}
    adj: dict[str, list[str]] = {task_id: [] for task_id in by_id}
    for task in tasks:
        task_id = task["id"]
        depends_on = task.get("depends_on", [])
        if depends_on is None:
            depends_on = []
        if not isinstance(depends_on, list):
            errors.append(f"Task '{task_id}' depends_on must be a list of task id strings")
            continue
        seen_dependencies: set[str] = set()
        for dependency in depends_on:
            if not isinstance(dependency, str) or not dependency.strip():
                errors.append(
                    f"Task '{task_id}' depends_on entries must be non-empty strings"
                )
                continue
            if dependency in seen_dependencies:
                errors.append(f"Task '{task_id}' has duplicate dependency '{dependency}'")
                continue
            seen_dependencies.add(dependency)
            if dependency not in by_id:
                errors.append(f"Task '{task_id}' depends on unknown task '{dependency}'")
                continue
            adj[dependency].append(task_id)
            in_deg[task_id] += 1

    if errors:
        return False, [], errors

    queue: deque[str] = deque(sorted(task_id for task_id, deg in in_deg.items() if deg == 0))
    order: list[str] = []
    while queue:
        current = queue.popleft()
        order.append(current)
        for successor in sorted(adj[current]):
            in_deg[successor] -= 1
            if in_deg[successor] == 0:
                queue.append(successor)

    if len(order) != len(tasks):
        cyclic = sorted(task_id for task_id in by_id if task_id not in set(order))
        errors.append(f"Cyclic dependency detected across tasks: {cyclic}")
        return False, [], errors

    return True, order, []


def check_finops(budget_usd: Any, spent_usd: Any) -> tuple[bool, dict[str, Any]]:
    """Enforce default 60% warn, 75% alert, and 100% hard halt Token FinOps thresholds."""
    if budget_usd is None:
        return True, {"status": "UNSPECIFIED", "utilization_pct": None, "halt": False}
    if isinstance(budget_usd, bool):
        return False, {"status": "INVALID_BUDGET", "utilization_pct": 100.0, "halt": True}
    try:
        budget = float(budget_usd)
    except (TypeError, ValueError):
        return False, {"status": "INVALID_BUDGET", "utilization_pct": 100.0, "halt": True}
    if not math.isfinite(budget) or budget <= 0:
        return False, {"status": "INVALID_BUDGET", "utilization_pct": 100.0, "halt": True}
    if spent_usd is None:
        spent = 0.0
    else:
        if isinstance(spent_usd, bool):
            return False, {"status": "INVALID_SPEND", "utilization_pct": None, "halt": True}
        try:
            spent = float(spent_usd)
        except (TypeError, ValueError):
            return False, {"status": "INVALID_SPEND", "utilization_pct": None, "halt": True}
        if not math.isfinite(spent):
            return False, {"status": "INVALID_SPEND", "utilization_pct": None, "halt": True}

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
    if isinstance(iterations, bool) or not isinstance(iterations, int) or iterations <= 0:
        return False, {
            "passed": False,
            "acyclic": False,
            "errors": ["iterations must be a positive integer"],
        }

    tasks, scopes_by_id, shape_errors = validate_delivery_tasks(payload)
    if shape_errors:
        return False, {
            "passed": False,
            "acyclic": False,
            "errors": shape_errors,
        }

    ok_dag, order, dag_errors = topological_order(tasks)
    fin_ok, fin_info = check_finops(payload.get("budget_usd"), payload.get("spent_usd"))

    errors = list(dag_errors)
    if not fin_ok:
        errors.append(
            f"FinOps circuit breaker tripped: {fin_info['status']} "
            f"({fin_info['utilization_pct']}%)"
        )

    if not ok_dag:
        return False, {
            "passed": False,
            "acyclic": False,
            "finops": fin_info,
            "errors": errors,
        }

    by_id = {task["id"]: task for task in tasks}
    mu: dict[str, float] = {}
    for task in tasks:
        optimistic = float(task["optimistic"])
        most_likely = float(task["most_likely"])
        pessimistic = float(task["pessimistic"])
        if not (0 <= optimistic <= most_likely <= pessimistic):
            errors.append(
                f"Task '{task['id']}' invalid PERT bounds "
                f"(O={optimistic}, M={most_likely}, P={pessimistic})"
            )
            return False, {"passed": False, "acyclic": True, "errors": errors}
        mu[task["id"]] = (optimistic + 4.0 * most_likely + pessimistic) / 6.0

    errors.extend(find_parallel_write_scope_overlaps(tasks, order, scopes_by_id))

    es: dict[str, float] = {}
    ef: dict[str, float] = {}
    for task_id in order:
        dependencies = by_id[task_id].get("depends_on") or []
        es[task_id] = max((ef[dependency] for dependency in dependencies), default=0.0)
        ef[task_id] = es[task_id] + mu[task_id]

    project_mean = max(ef.values())
    successors: dict[str, list[str]] = {task["id"]: [] for task in tasks}
    for task in tasks:
        for dependency in task.get("depends_on") or []:
            successors[dependency].append(task["id"])

    ls: dict[str, float] = {}
    lf: dict[str, float] = {}
    for task_id in reversed(order):
        lf[task_id] = min(
            (ls[successor] for successor in successors[task_id]), default=project_mean
        )
        ls[task_id] = lf[task_id] - mu[task_id]

    critical_path = [
        task_id for task_id in order if abs(ls[task_id] - es[task_id]) < 1e-6
    ]

    rng = random.Random(seed)
    totals: list[float] = []
    for _ in range(iterations):
        run_ef: dict[str, float] = {}
        for task_id in order:
            task = by_id[task_id]
            duration = _pert_sample(
                rng,
                float(task["optimistic"]),
                float(task["most_likely"]),
                float(task["pessimistic"]),
            )
            start = max(
                (run_ef[dependency] for dependency in (task.get("depends_on") or [])),
                default=0.0,
            )
            run_ef[task_id] = start + duration
        totals.append(max(run_ef.values()))
    totals.sort()

    def quantile(probability: float) -> float:
        index = min(
            len(totals) - 1,
            max(0, math.ceil(probability * len(totals)) - 1),
        )
        return round(totals[index], 2)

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
    """Verify DAG shape/cycles, CPM/Monte Carlo quantiles, write scopes, iterations, and FinOps."""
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
    ok, report = analyze_delivery_plan(acyclic_plan, iterations=2000, seed=42)
    assert ok and report["acyclic"], f"Valid acyclic plan failed: {report}"
    assert report["critical_path"] == ["A", "B", "D"], (
        f"Unexpected critical path: {report['critical_path']}"
    )
    assert report["percentiles"]["P50"] <= report["percentiles"]["P85"] <= report["percentiles"]["P95"]
    assert report["finops"]["status"] == "OK"

    parallel_ok_plan = {
        "tasks": [
            {
                "id": "backend",
                "optimistic": 1,
                "most_likely": 2,
                "pessimistic": 3,
                "depends_on": [],
                "write_scope": "internal/invoice/**",
            },
            {
                "id": "frontend",
                "optimistic": 1,
                "most_likely": 2,
                "pessimistic": 3,
                "depends_on": [],
                "write_scope": ["web/src/evals/**", "tests/e2e/**"],
            },
            {
                "id": "python-tests",
                "optimistic": 1,
                "most_likely": 1,
                "pessimistic": 2,
                "depends_on": [],
                "write_scope": "tests/unit/*.py",
            },
            {
                "id": "ts-tests",
                "optimistic": 1,
                "most_likely": 1,
                "pessimistic": 2,
                "depends_on": [],
                "write_scope": "tests/unit/*.ts",
            },
        ]
    }
    ok_parallel, rep_parallel = analyze_delivery_plan(
        parallel_ok_plan, iterations=200, seed=42
    )
    assert ok_parallel, f"Disjoint parallel write scopes rejected: {rep_parallel.get('errors')}"

    ordered_overlap_plan = {
        "tasks": [
            {
                "id": "A",
                "optimistic": 1,
                "most_likely": 1,
                "pessimistic": 2,
                "depends_on": [],
                "write_scope": "internal/service/**",
            },
            {
                "id": "B",
                "optimistic": 1,
                "most_likely": 1,
                "pessimistic": 2,
                "depends_on": ["A"],
                "write_scope": "internal/service/**",
            },
        ]
    }
    ok_ordered, rep_ordered = analyze_delivery_plan(
        ordered_overlap_plan, iterations=200, seed=42
    )
    assert ok_ordered, f"Sequential overlapping scopes rejected: {rep_ordered.get('errors')}"

    overlap_plan = {
        "tasks": [
            {
                "id": "server",
                "optimistic": 1,
                "most_likely": 2,
                "pessimistic": 3,
                "depends_on": [],
                "write_scope": "internal/invoice/**",
            },
            {
                "id": "api",
                "optimistic": 1,
                "most_likely": 2,
                "pessimistic": 3,
                "depends_on": [],
                "write_scope": "internal/invoice/api/**",
            },
        ]
    }
    ok_overlap, rep_overlap = analyze_delivery_plan(
        overlap_plan, iterations=200, seed=42
    )
    assert not ok_overlap and not rep_overlap["passed"], "write_scope overlap was not rejected"
    assert any(
        "overlapping write_scope" in error for error in rep_overlap["errors"]
    ), f"Missing write_scope overlap error: {rep_overlap['errors']}"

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

    duplicate_id_plan = {
        "tasks": [
            {"id": "A", "optimistic": 1, "most_likely": 1, "pessimistic": 2, "depends_on": []},
            {"id": "A", "optimistic": 1, "most_likely": 1, "pessimistic": 2, "depends_on": []},
        ]
    }
    ok_dup, rep_dup = analyze_delivery_plan(duplicate_id_plan, iterations=200, seed=42)
    assert not ok_dup and any(
        "Duplicate task id" in error for error in rep_dup["errors"]
    ), f"Duplicate task id not rejected: {rep_dup['errors']}"

    malformed_payloads: list[tuple[Any, str]] = [
        (None, "Plan payload must be a JSON object"),
        ([], "Plan payload must be a JSON object"),
        ({"tasks": "not-a-list"}, "must be a list"),
        ({"tasks": []}, "Plan contains no tasks"),
        ({"tasks": [42]}, "must be an object"),
        ({"tasks": [{"optimistic": 1, "most_likely": 1, "pessimistic": 2}]}, "id"),
        (
            {"tasks": [{"id": "A", "optimistic": "1", "most_likely": 1, "pessimistic": 2}]},
            "finite number",
        ),
        (
            {"tasks": [{"id": "A", "optimistic": 1, "most_likely": 1, "pessimistic": 2, "depends_on": "B"}]},
            "list of task id strings",
        ),
        (
            {"tasks": [{"id": "A", "optimistic": 1, "most_likely": 1, "pessimistic": 2, "depends_on": [7]}]},
            "non-empty strings",
        ),
        (
            {
                "tasks": [
                    {"id": "A", "optimistic": 1, "most_likely": 1, "pessimistic": 2, "depends_on": []},
                    {"id": "B", "optimistic": 1, "most_likely": 1, "pessimistic": 2, "depends_on": ["missing"]},
                ]
            },
            "unknown task",
        ),
        (
            {"tasks": [{"id": "A", "optimistic": 1, "most_likely": 1, "pessimistic": 2, "write_scope": 123}]},
            "string or list",
        ),
        (
            {"tasks": [{"id": "A", "optimistic": 1, "most_likely": 1, "pessimistic": 2, "write_scope": "../outside/**"}]},
            "invalid write_scope",
        ),
    ]
    for bad_payload, expected_error in malformed_payloads:
        ok_bad, rep_bad = analyze_delivery_plan(bad_payload, iterations=200, seed=42)
        assert not ok_bad and not rep_bad["passed"], f"Malformed payload accepted: {bad_payload}"
        assert any(
            expected_error in error for error in rep_bad["errors"]
        ), f"Unexpected malformed-payload error for {bad_payload}: {rep_bad['errors']}"

    for bad_iterations in (0, -10, 1.5, True, "100"):
        ok_iter, rep_iter = analyze_delivery_plan(
            acyclic_plan, iterations=bad_iterations, seed=42
        )
        assert not ok_iter and any(
            "iterations must be a positive integer" in error
            for error in rep_iter["errors"]
        ), f"Invalid iterations {bad_iterations!r} not rejected: {rep_iter['errors']}"

    invalid_finops_plan = {
        "budget_usd": "not-a-number",
        "spent_usd": 1.0,
        "tasks": [{"id": "Z", "optimistic": 1, "most_likely": 1, "pessimistic": 1, "depends_on": []}],
    }
    ok_invalid_fin, rep_invalid_fin = analyze_delivery_plan(
        invalid_finops_plan, iterations=200, seed=42
    )
    assert not ok_invalid_fin and rep_invalid_fin["finops"]["halt"], "Invalid budget not rejected"

    over_budget_plan = {
        "budget_usd": 100.0,
        "spent_usd": 105.0,
        "tasks": [{"id": "Z", "optimistic": 1, "most_likely": 1, "pessimistic": 1, "depends_on": []}],
    }
    ok_fin, rep_fin = analyze_delivery_plan(over_budget_plan, iterations=200, seed=42)
    assert not ok_fin and rep_fin["finops"]["halt"], "FinOps 100% halt failed"

    print(
        "forecast_delivery.py --self-test PASSED "
        "(DAG shape/cycles, CPM, PERT P85, write-scope isolation, iterations, and FinOps halt)"
    )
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

    try:
        payload = json.loads(args.input.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        print(
            json.dumps(
                {
                    "passed": False,
                    "acyclic": False,
                    "errors": [f"Failed to read plan JSON: {exc}"],
                },
                indent=2,
            )
        )
        return 1

    passed, report = analyze_delivery_plan(payload, iterations=args.iterations, seed=args.seed)
    print(json.dumps(report, indent=2))
    return 0 if passed else 1


if __name__ == "__main__":
    sys.exit(main())
