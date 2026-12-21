#!/usr/bin/env python3
"""Score discovery assumptions and fail closed on unvalidated high-risk bets."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Any

HIGH_RISK_THRESHOLD = 15
IMPACT_TIERS = {"critical": 5, "high": 4, "medium": 3, "low": 2}
RESOLVED_STATUSES = {"validated", "invalidated", "superseded"}


def _coerce_impact(item: dict[str, Any]) -> int | None:
    impact = item.get("impact")
    if isinstance(impact, int) and not isinstance(impact, bool) and 1 <= impact <= 5:
        return impact
    tier = str(item.get("impact_assessment", "")).strip().lower()
    return IMPACT_TIERS.get(tier)


def _coerce_confidence(item: dict[str, Any]) -> int | None:
    confidence = item.get("confidence")
    if isinstance(confidence, int) and not isinstance(confidence, bool) and 1 <= confidence <= 5:
        return confidence
    rating = item.get("confidence_rating")
    if isinstance(rating, (int, float)) and not isinstance(rating, bool) and 0.0 <= float(rating) <= 1.0:
        return max(1, min(5, round(float(rating) * 5)))
    return None


def evaluate_discovery_pack(payload: dict[str, Any]) -> tuple[bool, dict[str, Any]]:
    """Compute risk scores (impact * (6 - confidence)) and verify gate readiness.

    Accepts either the discovery scoring shape (impact/confidence 1-5) or the
    canonical assumptions-ledger shape (impact_assessment/confidence_rating).
    """
    errors: list[str] = []
    warnings: list[str] = []
    scored: list[dict[str, Any]] = []

    kill_criteria = payload.get("kill_criteria") or []
    kill_reference = str(payload.get("kill_criteria_reference", "")).strip()
    if (not isinstance(kill_criteria, list) or len(kill_criteria) == 0) and not kill_reference:
        errors.append("Missing pre-committed kill criteria (provide kill_criteria or kill_criteria_reference) [KILL-EARLY LOCK violation]")

    assumptions = payload.get("assumptions")
    if not isinstance(assumptions, list) or len(assumptions) == 0:
        errors.append("Assumptions list is missing or empty")
        return False, {"passed": False, "errors": errors, "warnings": warnings, "scored": scored}

    for idx, item in enumerate(assumptions):
        if not isinstance(item, dict):
            errors.append(f"ASM-{idx + 1:02d}: assumption entry must be an object (got {type(item).__name__})")
            continue
        aid = item.get("id") or item.get("assumption_id") or f"ASM-{idx + 1:02d}"
        impact = _coerce_impact(item)
        confidence = _coerce_confidence(item)
        status = str(item.get("status", "pending")).lower()
        experiment = str(
            item.get("validation_experiment") or item.get("unblocking_verification_path") or ""
        ).strip()

        if impact is None:
            errors.append(
                f"{aid}: provide integer impact 1..5 or impact_assessment critical|high|medium|low"
            )
            continue
        if confidence is None:
            errors.append(
                f"{aid}: provide integer confidence 1..5 or confidence_rating 0.0..1.0"
            )
            continue

        risk_score = impact * (6 - confidence)
        resolved = status in RESOLVED_STATUSES
        scored.append(
            {
                "id": aid,
                "risk_score": risk_score,
                "status": status,
                "blocking": risk_score >= HIGH_RISK_THRESHOLD and not resolved,
            }
        )
        if status not in RESOLVED_STATUSES and status not in {"pending", "untested"}:
            warnings.append(f"{aid}: unrecognized status '{status}' treated as unresolved")

        if risk_score >= HIGH_RISK_THRESHOLD and not resolved:
            if status in {"pending", "untested"} and not experiment:
                errors.append(
                    f"{aid}: risk_score={risk_score} (>= {HIGH_RISK_THRESHOLD}) has no validation experiment"
                )
            else:
                errors.append(
                    f"{aid}: blocking unvalidated high-risk assumption (risk_score={risk_score}, status={status})"
                )

    passed = len(errors) == 0
    return passed, {
        "passed": passed,
        "initiative": payload.get("initiative") or payload.get("project_or_ticket_ref", "unknown"),
        "total_assumptions": len(assumptions),
        "blocking_count": sum(1 for s in scored if s["blocking"]),
        "scored": scored,
        "errors": errors,
        "warnings": warnings,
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

    canonical_ledger = {
        "contract_type": "assumptions-ledger",
        "ledger_id": "ASM-2026-12-20-checkout",
        "project_or_ticket_ref": "FT-2026-12-20-checkout",
        "kill_criteria_reference": "solution-brief://checkout#decision-criteria",
        "assumptions": [
            {
                "assumption_id": "ASM-001",
                "statement": "Guests prefer one-click checkout",
                "category": "user_experience",
                "confidence_rating": 0.8,
                "impact_assessment": "high",
                "unblocking_verification_path": "Prototype test with 8 users",
                "status": "validated",
            }
        ],
    }
    ok_ledger, report_ledger = evaluate_discovery_pack(canonical_ledger)
    assert ok_ledger and report_ledger["scored"][0]["risk_score"] == 8, f"Expected canonical ledger pass, got {report_ledger}"

    malformed_pack = {"kill_criteria": ["abort"], "assumptions": ["not-an-object"]}
    not_ok, report_malformed = evaluate_discovery_pack(malformed_pack)
    assert not not_ok and "must be an object" in report_malformed["errors"][0], (
        f"Expected graceful malformed-entry rejection, got {report_malformed}"
    )

    bool_pack = {"kill_criteria": ["abort"], "assumptions": [{"id": "ASM-BOOL", "impact": True, "confidence": 3}]}
    bool_ok, bool_report = evaluate_discovery_pack(bool_pack)
    assert not bool_ok and "ASM-BOOL" in bool_report["errors"][0], (
        f"Expected boolean impact rejection, got {bool_report}"
    )
    print("score_assumptions.py --self-test PASSED (canonical + discovery shapes, fail-closed, malformed input)")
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
