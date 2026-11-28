#!/usr/bin/env python3
"""Score discovery assumptions and fail closed on unvalidated high-risk bets."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Any

HIGH_RISK_THRESHOLD = 15


def evaluate_discovery_pack(payload: dict[str, Any]) -> tuple[bool, dict[str, Any]]:
    """Compute risk scores (impact * (6 - confidence)) and verify gate readiness."""
    errors: list[str] = []
    scored: list[dict[str, Any]] = []

    kill_criteria = payload.get("kill_criteria") or []
    if not isinstance(kill_criteria, list) or len(kill_criteria) == 0:
        errors.append("Missing pre-committed kill_criteria list (KILL-EARLY LOCK violation)")

    assumptions = payload.get("assumptions")
    if not isinstance(assumptions, list) or len(assumptions) == 0:
        errors.append("Assumptions list is missing or empty")
        return False, {"passed": False, "errors": errors, "scored": scored}

    for idx, item in enumerate(assumptions):
        aid = item.get("id") or f"ASM-{idx + 1:02d}"
        impact = item.get("impact")
        confidence = item.get("confidence")
        status = str(item.get("status", "pending")).lower()
        experiment = str(item.get("validation_experiment", "")).strip()

        if not isinstance(impact, int) or not (1 <= impact <= 5):
            errors.append(f"{aid}: impact must be integer 1..5 (got {impact!r})")
            continue
        if not isinstance(confidence, int) or not (1 <= confidence <= 5):
            errors.append(f"{aid}: confidence must be integer 1..5 (got {confidence!r})")
            continue

        risk_score = impact * (6 - confidence)
        scored.append(
            {
                "id": aid,
                "risk_score": risk_score,
                "status": status,
                "blocking": risk_score >= HIGH_RISK_THRESHOLD and status != "validated",
            }
        )

        if risk_score >= HIGH_RISK_THRESHOLD and status != "validated":
            if status in {"pending", "untested"} and not experiment:
                errors.append(
                    f"{aid}: risk_score={risk_score} (>= {HIGH_RISK_THRESHOLD}) has no validation_experiment"
                )
            else:
                errors.append(
                    f"{aid}: blocking unvalidated high-risk assumption (risk_score={risk_score}, status={status})"
                )

    passed = len(errors) == 0
    return passed, {
        "passed": passed,
        "initiative": payload.get("initiative", "unknown"),
        "total_assumptions": len(assumptions),
        "blocking_count": sum(1 for s in scored if s["blocking"]),
        "scored": scored,
        "errors": errors,
    }


def run_self_test() -> int:
    """Verify passing and fail-closed scenarios."""
    good_pack = {
        "initiative": "checkout-hybrid-quoting",
        "kill_criteria": ["Abort if prototype task completion < 80%"],
        "assumptions": [
            {
                "id": "ASM-01",
                "statement": "Deterministic calculator eliminates arithmetic errors",
                "impact": 5,
                "confidence": 4,
                "validation_experiment": "30-case RFQ benchmark",
                "status": "validated",
            }
        ],
    }
    ok, report_ok = evaluate_discovery_pack(good_pack)
    assert ok and report_ok["blocking_count"] == 0, f"Expected pass, got {report_ok}"

    blocked_pack = {
        "initiative": "untested-agent",
        "kill_criteria": [],
        "assumptions": [
            {
                "id": "ASM-99",
                "statement": "Users trust unverified legal advice",
                "impact": 5,
                "confidence": 1,
                "validation_experiment": "",
                "status": "pending",
            }
        ],
    }
    bad, report_bad = evaluate_discovery_pack(blocked_pack)
    assert not bad and report_bad["blocking_count"] == 1, f"Expected fail-closed, got {report_bad}"
    assert len(report_bad["errors"]) >= 2
    print("score_assumptions.py --self-test PASSED (validated pass & fail-closed gate)")
    return 0


def main() -> int:
    parser = argparse.ArgumentParser(description="Score product discovery assumptions.")
    parser.add_argument("--input", type=Path, help="Path to discovery assumptions JSON file")
    parser.add_argument("--self-test", action="store_true", help="Run internal self-tests")
    args = parser.parse_args()

    if args.self_test:
        return run_self_test()

    if not args.input:
        parser.error("Provide --input <file.json> or --self-test")

    payload = json.loads(args.input.read_text(encoding="utf-8"))
    passed, report = evaluate_discovery_pack(payload)
    print(json.dumps(report, indent=2))
    return 0 if passed else 1


if __name__ == "__main__":
    sys.exit(main())
