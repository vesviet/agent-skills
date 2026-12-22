#!/usr/bin/env python3
"""Deterministic Explicit-State Property Checker & Verification Ledger Auditor.

Pure-stdlib CLI implementing:
1) Six-property BFS model checker (`state`, `transitions`, `pre`, `post`, `invariants`, `liveness`)
   with honest `exhaustive` vs `bounded` (`not_decided`) bounds reporting.
2) Tamper-evident `verify/ledger.tsv` auditor enforcing live SHA-256 `covers_hash` freshness
   and mandatory planted-bug RED proof logs before allowing `holds`.
"""

from __future__ import annotations

import argparse
from collections import deque
import csv
import hashlib
import json
from pathlib import Path
import sys
from typing import Any, Callable


def canonical_key(state: dict[str, Any]) -> str:
    return json.dumps(state, sort_keys=True, separators=(",", ":"))


def compute_covers_hash(paths: list[str], repo_root: Path) -> str | None:
    """Compute 16-char normalized SHA-256 digest over existing covered files."""
    hasher = hashlib.sha256()
    for rel in sorted(p.strip() for p in paths if p.strip()):
        fp = (repo_root / rel).resolve()
        if not fp.is_file():
            return None
        data = fp.read_bytes().replace(b"\r\n", b"\n")
        hasher.update(rel.encode("utf-8"))
        hasher.update(b"\x00")
        hasher.update(data)
        hasher.update(b"\x00")
    return hasher.hexdigest()[:16]


def run_bfs_model(
    model: dict[str, Any],
    max_states: int = 200_000,
) -> dict[str, Any]:
    """Execute explicit-state BFS verifying pre, post, invariants, deadlock, and liveness."""
    init_state = model["init"]()
    terminal_fn: Callable[[dict[str, Any]], bool] = model["terminal"]
    invariants: list[tuple[str, Callable[[dict[str, Any]], bool]]] = model["invariants"]
    actions: list[dict[str, Any]] = model["actions"]
    liveness_rules: list[dict[str, Any]] = model.get("liveness", [])

    visited: dict[str, dict[str, Any]] = {}
    adj: dict[str, list[str]] = {}
    parent: dict[str, tuple[str | None, str | None]] = {}
    failures: list[str] = []

    start_key = canonical_key(init_state)
    visited[start_key] = init_state
    parent[start_key] = (None, None)
    queue: deque[str] = deque([start_key])
    bounded = False
    transitions_checked = 0

    while queue:
        if len(visited) >= max_states and queue:
            bounded = True
            break
        cur_key = queue.popleft()
        cur_state = visited[cur_key]
        adj.setdefault(cur_key, [])

        for inv_name, inv_fn in invariants:
            if not inv_fn(cur_state):
                failures.append(f"FAIL invariant[{inv_name}]: state={canonical_key(cur_state)}")
                return {
                    "passed": False,
                    "mode": "bounded" if bounded else "exhaustive",
                    "states_visited": len(visited),
                    "transitions_checked": transitions_checked,
                    "failures": failures,
                    "liveness": [],
                }

        enabled_count = 0
        for act in actions:
            act_name = act["name"]
            for param in act["params"](cur_state):
                expected_allowed = bool(act["pre"](cur_state, param))
                actual_allowed = True
                next_state = None
                try:
                    next_state = act["apply"](cur_state, param)
                except ValueError:
                    actual_allowed = False

                if expected_allowed != actual_allowed:
                    failures.append(
                        f"FAIL guard[{act_name}({param})]: pre={expected_allowed} != actual={actual_allowed}"
                    )
                    return {
                        "passed": False,
                        "mode": "bounded" if bounded else "exhaustive",
                        "states_visited": len(visited),
                        "transitions_checked": transitions_checked,
                        "failures": failures,
                        "liveness": [],
                    }

                if actual_allowed and next_state is not None:
                    enabled_count += 1
                    transitions_checked += 1
                    if not act["post"](cur_state, next_state, param):
                        failures.append(
                            f"FAIL postcondition[{act_name}({param})]: before={canonical_key(cur_state)} after={canonical_key(next_state)}"
                        )
                        return {
                            "passed": False,
                            "mode": "bounded" if bounded else "exhaustive",
                            "states_visited": len(visited),
                            "transitions_checked": transitions_checked,
                            "failures": failures,
                            "liveness": [],
                        }
                    nxt_key = canonical_key(next_state)
                    adj[cur_key].append(nxt_key)
                    if nxt_key not in visited:
                        if len(visited) >= max_states:
                            bounded = True
                            break
                        visited[nxt_key] = next_state
                        parent[nxt_key] = (cur_key, f"{act_name}({param})")
                        queue.append(nxt_key)
            if bounded:
                break

        if not bounded and enabled_count == 0 and not terminal_fn(cur_state):
            failures.append(f"FAIL deadlock: non-terminal sink state={canonical_key(cur_state)}")
            return {
                "passed": False,
                "mode": "exhaustive",
                "states_visited": len(visited),
                "transitions_checked": transitions_checked,
                "failures": failures,
                "liveness": [],
            }

    liveness_results: list[dict[str, str]] = []
    if bounded:
        for rule in liveness_rules:
            liveness_results.append({"name": rule["name"], "status": "not_decided"})
    else:
        for rule in liveness_rules:
            from_fn = rule["from"]
            to_fn = rule["to"]
            to_keys = {k for k, st in visited.items() if to_fn(st)}
            rev_adj: dict[str, list[str]] = {k: [] for k in visited}
            for u, nbrs in adj.items():
                for v in nbrs:
                    rev_adj[v].append(u)
            can_reach_to = set(to_keys)
            rq: deque[str] = deque(to_keys)
            while rq:
                node = rq.popleft()
                for prev_node in rev_adj.get(node, []):
                    if prev_node not in can_reach_to:
                        can_reach_to.add(prev_node)
                        rq.append(prev_node)
            violators = [k for k, st in visited.items() if from_fn(st) and k not in can_reach_to]
            if violators:
                failures.append(f"FAIL liveness[{rule['name']}]: {len(violators)} state(s) cannot reach goal")
                liveness_results.append({"name": rule["name"], "status": "failed"})
            else:
                liveness_results.append({"name": rule["name"], "status": "holds"})

    return {
        "passed": len(failures) == 0,
        "mode": "bounded" if bounded else "exhaustive",
        "states_visited": len(visited),
        "transitions_checked": transitions_checked,
        "failures": failures,
        "liveness": liveness_results,
    }


def _build_order_model(inject_refund_bug: bool = False) -> dict[str, Any]:
    """Reference 5-action finite order lifecycle model used by check-demo-model and --self-test."""
    def pay(s: dict[str, Any], amt: int) -> dict[str, Any]:
        if s["status"] != "open" or isinstance(amt, bool) or not isinstance(amt, int) or amt < 1 or s["paid"] + amt > s["total"]:
            raise ValueError("invalid payment")
        paid = s["paid"] + amt
        return {**s, "paid": paid, "status": "paid" if paid == s["total"] else "open"}

    def ship(s: dict[str, Any], _: Any) -> dict[str, Any]:
        if s["status"] != "paid":
            raise ValueError("not paid")
        return {**s, "status": "shipped"}

    def deliver(s: dict[str, Any], _: Any) -> dict[str, Any]:
        if s["status"] != "shipped":
            raise ValueError("not shipped")
        return {**s, "status": "delivered"}

    def cancel(s: dict[str, Any], _: Any) -> dict[str, Any]:
        if s["status"] not in ("open", "paid"):
            raise ValueError("cannot cancel")
        return {**s, "status": "cancelled"}

    def refund(s: dict[str, Any], _: Any) -> dict[str, Any]:
        if s["status"] != "cancelled":
            raise ValueError("not cancelled")
        if not inject_refund_bug and s["refunded"] >= s["paid"]:
            raise ValueError("already refunded")
        return {**s, "refunded": s["refunded"] + s["paid"] if inject_refund_bug else s["paid"]}

    return {
        "name": "order_workflow_total_3",
        "init": lambda: {"total": 3, "status": "open", "paid": 0, "refunded": 0},
        "terminal": lambda s: s["status"] == "delivered" or (s["status"] == "cancelled" and s["refunded"] == s["paid"]),
        "invariants": [
            ("paid_bounded", lambda s: 0 <= s["paid"] <= s["total"]),
            ("refund_bounded", lambda s: 0 <= s["refunded"] <= s["paid"]),
            ("paid_status_exact", lambda s: s["status"] != "paid" or s["paid"] == s["total"]),
        ],
        "actions": [
            {
                "name": "pay",
                "params": lambda _: [0, 1, 2, 3, 4],
                "pre": lambda s, a: s["status"] == "open" and 1 <= a <= (s["total"] - s["paid"]),
                "apply": pay,
                "post": lambda b, a, p: a["paid"] == b["paid"] + p,
            },
            {
                "name": "ship",
                "params": lambda _: [None],
                "pre": lambda s, _: s["status"] == "paid",
                "apply": ship,
                "post": lambda b, a, _: a["status"] == "shipped" and a["paid"] == b["paid"],
            },
            {
                "name": "deliver",
                "params": lambda _: [None],
                "pre": lambda s, _: s["status"] == "shipped",
                "apply": deliver,
                "post": lambda b, a, _: a["status"] == "delivered",
            },
            {
                "name": "cancel",
                "params": lambda _: [None],
                "pre": lambda s, _: s["status"] in ("open", "paid"),
                "apply": cancel,
                "post": lambda b, a, _: a["status"] == "cancelled",
            },
            {
                "name": "refund",
                "params": lambda _: [None],
                "pre": lambda s, _: s["status"] == "cancelled" and s["refunded"] < s["paid"],
                "apply": refund,
                "post": lambda b, a, _: a["refunded"] == a["paid"],
            },
        ],
        "liveness": [
            {
                "name": "eventually_settled",
                "from": lambda s: s["status"] == "open",
                "to": lambda s: s["status"] == "delivered" or (s["status"] == "cancelled" and s["refunded"] == s["paid"]),
            }
        ],
    }


def audit_ledger_rows(
    rows: list[dict[str, str]],
    repo_root: Path,
    hash_override: dict[str, str | None] | None = None,
    red_override: dict[str, str] | None = None,
) -> dict[str, Any]:
    """Audit verify/ledger.tsv rows enforcing live hash freshness and planted-bug red proofs."""
    if not rows:
        return {"passed": False, "issues": ["empty verification ledger"], "row_states": []}

    issues: list[str] = []
    row_states: list[dict[str, str]] = []
    required_cols = {
        "id", "kind", "property", "covers", "covers_hash", "command", "level", "red", "status", "ran_hash"
    }

    for idx, row in enumerate(rows, start=1):
        missing = sorted(required_cols - set(row.keys()))
        if missing:
            issues.append(f"row {idx}: missing columns {missing}")
            continue
        rid = row["id"].strip()
        kind = row["kind"].strip()
        prop = row["property"].strip()
        status = row["status"].strip()

        if kind == "waived" or status == "waived":
            if len(prop) < 10:
                issues.append(f"{rid}: waived row requires explicit rationale (>=10 chars)")
                row_states.append({"id": rid, "computed_status": "blocked_waiver"})
            else:
                row_states.append({"id": rid, "computed_status": "waived"})
            continue

        covers = [p.strip() for p in row["covers"].split(",") if p.strip()]
        if hash_override is not None and rid in hash_override:
            live_hash = hash_override[rid]
        else:
            live_hash = compute_covers_hash(covers, repo_root)

        if live_hash is None:
            issues.append(f"{rid}: covered path missing on disk ({covers})")
            row_states.append({"id": rid, "computed_status": "broken"})
            continue

        if live_hash != row["covers_hash"].strip() or row["covers_hash"].strip() != row["ran_hash"].strip():
            issues.append(
                f"{rid}: stale hash (live={live_hash}, covers_hash={row['covers_hash']}, ran_hash={row['ran_hash']})"
            )
            row_states.append({"id": rid, "computed_status": "stale"})
            continue

        red_rel = row["red"].strip()
        if red_override is not None and rid in red_override:
            red_text = red_override[rid]
        else:
            red_path = (repo_root / red_rel).resolve() if red_rel and red_rel != "-" else None
            red_text = red_path.read_text(encoding="utf-8") if red_path and red_path.is_file() else ""

        if "FAIL" not in red_text:
            issues.append(f"{rid}: unproven — planted-bug red log missing FAIL evidence ({red_rel})")
            row_states.append({"id": rid, "computed_status": "unproven"})
            continue

        if status != "holds":
            issues.append(f"{rid}: non-holding status '{status}'")
            row_states.append({"id": rid, "computed_status": status})
            continue

        row_states.append({"id": rid, "computed_status": "holds"})

    return {"passed": len(issues) == 0, "issues": issues, "row_states": row_states}


def load_tsv(path: Path) -> list[dict[str, str]]:
    with path.open("r", encoding="utf-8", newline="") as fh:
        return list(csv.DictReader(fh, delimiter="\t"))


def run_self_test() -> int:
    clean_res = run_bfs_model(_build_order_model(inject_refund_bug=False))
    assert clean_res["passed"] is True, f"expected clean model pass: {clean_res}"
    assert clean_res["mode"] == "exhaustive", clean_res
    assert clean_res["liveness"] == [{"name": "eventually_settled", "status": "holds"}], clean_res

    bug_res = run_bfs_model(_build_order_model(inject_refund_bug=True))
    assert bug_res["passed"] is False, "expected planted refund bug to fail"
    assert any("guard[refund(None)]" in f or "invariant" in f for f in bug_res["failures"]), bug_res

    bounded_res = run_bfs_model(_build_order_model(inject_refund_bug=False), max_states=3)
    assert bounded_res["mode"] == "bounded", bounded_res
    assert bounded_res["liveness"] == [{"name": "eventually_settled", "status": "not_decided"}], bounded_res

    sample_row = {
        "id": "order-conservation",
        "kind": "invariant",
        "property": "Paid never exceeds total and refunded never exceeds paid",
        "covers": "src/order.py",
        "covers_hash": "abcd1234ef567890",
        "command": "python verify/check_order.py",
        "level": "exhaustive",
        "red": "verify/red/order.txt",
        "status": "holds",
        "checked_at": "2026-11-29T10:00:00Z",
        "commit": "abc1234",
        "ran_hash": "abcd1234ef567890",
    }
    waived_row = {**sample_row, "id": "css-waiver", "kind": "waived", "property": "Static CSS styling only", "status": "waived"}

    ok_audit = audit_ledger_rows(
        [sample_row, waived_row],
        Path("."),
        hash_override={"order-conservation": "abcd1234ef567890"},
        red_override={"order-conservation": "FAIL invariant[refund_bounded]"},
    )
    assert ok_audit["passed"] is True, ok_audit

    stale_audit = audit_ledger_rows(
        [sample_row],
        Path("."),
        hash_override={"order-conservation": "0000000000000000"},
        red_override={"order-conservation": "FAIL invariant[refund_bounded]"},
    )
    assert stale_audit["passed"] is False and stale_audit["row_states"][0]["computed_status"] == "stale"

    unproven_audit = audit_ledger_rows(
        [sample_row],
        Path("."),
        hash_override={"order-conservation": "abcd1234ef567890"},
        red_override={"order-conservation": "PASS nothing failed"},
    )
    assert unproven_audit["passed"] is False and unproven_audit["row_states"][0]["computed_status"] == "unproven"

    print(
        f"verify_property_ledger.py --self-test PASSED "
        f"(exhaustive={clean_res['states_visited']} states, planted-bug caught, bounded=not_decided, ledger=stale+unproven)"
    )
    return 0


def main() -> int:
    parser = argparse.ArgumentParser(description="Formal 6-property BFS checker & verify/ledger.tsv auditor.")
    parser.add_argument("--self-test", action="store_true", help="Run built-in self-verification suite.")
    sub = parser.add_subparsers(dest="cmd")

    demo_p = sub.add_parser("check-demo-model", help="Run BFS checker on the reference order workflow model.")
    demo_p.add_argument("--max-states", type=int, default=200_000)

    audit_p = sub.add_parser("audit-ledger", help="Audit a verify/ledger.tsv file against live disk hashes and red proofs.")
    audit_p.add_argument("ledger", type=Path)
    audit_p.add_argument("--repo-root", type=Path, default=Path("."))

    args = parser.parse_args()
    if args.self_test:
        return run_self_test()
    if args.cmd == "check-demo-model":
        res = run_bfs_model(_build_order_model(inject_refund_bug=False), max_states=args.max_states)
        print(json.dumps(res, indent=2))
        return 0 if res["passed"] else 1
    if args.cmd == "audit-ledger":
        rows = load_tsv(args.ledger)
        res = audit_ledger_rows(rows, args.repo_root.resolve())
        print(json.dumps(res, indent=2))
        return 0 if res["passed"] else 1
    parser.print_help()
    return 2


if __name__ == "__main__":
    sys.exit(main())
