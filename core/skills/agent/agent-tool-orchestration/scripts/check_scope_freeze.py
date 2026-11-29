#!/usr/bin/env python3
"""Deterministic Scope-Freeze & Runaway Circuit-Breaker Checker.

Pure-stdlib CLI enforcing:
1) Scope freeze: every modified file path stays inside declared allowed prefixes.
2) Runaway circuit-breaker: halts loops after >= 3 consecutive identical-target failures
   or exceeding max total attempts.
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path
import sys
from typing import Any


def normalize_rel(p: str) -> str:
    return p.strip().replace("\\", "/").lstrip("./")


def check_scope(allowed_prefixes: list[str], changed_files: list[str]) -> dict[str, Any]:
    """Verify every changed file starts with one of the frozen allowed path prefixes."""
    prefixes = [normalize_rel(p) for p in allowed_prefixes if normalize_rel(p)]
    if not prefixes:
        return {"passed": False, "violations": changed_files, "reason": "empty allowed_prefixes"}

    violations: list[str] = []
    for f in changed_files:
        norm = normalize_rel(f)
        if not any(norm == pref or norm.startswith(pref.rstrip("/") + "/") for pref in prefixes):
            violations.append(norm)

    return {
        "passed": len(violations) == 0,
        "allowed_prefixes": prefixes,
        "checked_count": len(changed_files),
        "violations": violations,
    }


def check_circuit_breaker(
    attempt_history: list[dict[str, Any]],
    max_consecutive_failures: int = 3,
    max_total_attempts: int = 12,
) -> dict[str, Any]:
    """Halt runaway retry loops on >= max_consecutive_failures or budget exhaustion."""
    if len(attempt_history) >= max_total_attempts:
        return {
            "action": "halt_budget_exhausted",
            "tripped": True,
            "consecutive_failures": max_consecutive_failures,
            "total_attempts": len(attempt_history),
        }

    streak = 0
    last_target: str | None = None
    for item in attempt_history:
        target = str(item.get("target", "")).strip()
        outcome = str(item.get("outcome", "")).strip().lower()
        if outcome == "fail":
            streak = streak + 1 if target == last_target else 1
            last_target = target
            if streak >= max_consecutive_failures:
                return {
                    "action": "halt_simplify_or_escalate",
                    "tripped": True,
                    "consecutive_failures": streak,
                    "stalled_target": target,
                    "total_attempts": len(attempt_history),
                }
        else:
            streak = 0
            last_target = None

    return {
        "action": "continue",
        "tripped": False,
        "consecutive_failures": streak,
        "total_attempts": len(attempt_history),
    }


def run_self_test() -> int:
    ok_scope = check_scope(["core/skills/agent/", "tests/test_wave2.py"], ["core/skills/agent/a.md", "tests\\test_wave2.py"])
    assert ok_scope["passed"] is True, ok_scope

    breach = check_scope(["core/skills/agent/"], ["core/skills/agent/a.md", "core/roles/backend-developer.md"])
    assert breach["passed"] is False and breach["violations"] == ["core/roles/backend-developer.md"], breach

    cb_ok = check_circuit_breaker([
        {"target": "lint", "outcome": "fail"},
        {"target": "lint", "outcome": "pass"},
        {"target": "tests", "outcome": "fail"},
        {"target": "tests", "outcome": "fail"},
    ])
    assert cb_ok["tripped"] is False and cb_ok["action"] == "continue", cb_ok

    cb_trip = check_circuit_breaker([
        {"target": "tests/auth.py", "outcome": "fail"},
        {"target": "tests/auth.py", "outcome": "fail"},
        {"target": "tests/auth.py", "outcome": "fail"},
    ])
    assert cb_trip["tripped"] is True and cb_trip["action"] == "halt_simplify_or_escalate", cb_trip

    print("check_scope_freeze.py --self-test PASSED (scope prefix lock + 3-strikes circuit-breaker)")
    return 0


def main() -> int:
    parser = argparse.ArgumentParser(description="Check frozen write scope and 3-strikes circuit-breaker.")
    parser.add_argument("--self-test", action="store_true", help="Run built-in self-verification suite.")
    sub = parser.add_subparsers(dest="cmd")

    sc_p = sub.add_parser("check-scope")
    sc_p.add_argument("--allow", nargs="+", required=True)
    sc_p.add_argument("--files", nargs="+", required=True)

    cb_p = sub.add_parser("check-breaker")
    cb_p.add_argument("history_json", type=Path)

    args = parser.parse_args()
    if args.self_test:
        return run_self_test()
    if args.cmd == "check-scope":
        res = check_scope(args.allow, args.files)
        print(json.dumps(res, indent=2))
        return 0 if res["passed"] else 1
    if args.cmd == "check-breaker":
        hist = json.loads(args.history_json.read_text(encoding="utf-8"))
        res = check_circuit_breaker(hist)
        print(json.dumps(res, indent=2))
        return 0 if not res["tripped"] else 1
    parser.print_help()
    return 2


if __name__ == "__main__":
    sys.exit(main())
