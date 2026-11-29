#!/usr/bin/env python3
"""Deterministic Adversarial Solo Self-Challenge Auditor for review-code.

Validates single-model self-review records against:
- Explicit hostile seat + >= 5 suspicions with concrete Proof and Result
- Mapped fixes for every broken suspicion
- Mandatory different-seat Recheck (>= 3 items) whenever initial verdict is 'holds'
- Steelman rejection check flagging > 1/3 rejection ratio without steelman rationale
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path
import sys
from typing import Any


def audit_solo_challenge(payload: dict[str, Any]) -> dict[str, Any]:
    """Validate solo self-challenge artifact structure and adversarial rigor."""
    errors: list[str] = []
    warnings: list[str] = []

    seat = str(payload.get("seat", "")).strip()
    if len(seat) < 8:
        errors.append("missing or vague hostile 'seat' declaration")

    suspicions = payload.get("suspicions", [])
    if not isinstance(suspicions, list) or len(suspicions) < 5:
        errors.append(f"requires >= 5 falsifiable suspicions before testing (found {len(suspicions) if isinstance(suspicions, list) else 0})")
        suspicions = []

    broken_ids: set[str] = set()
    for idx, item in enumerate(suspicions, start=1):
        sid = str(item.get("id", f"S{idx}")).strip()
        claim = str(item.get("claim", "")).strip()
        proof = str(item.get("proof", "")).strip()
        result = str(item.get("result", "")).strip().lower()
        if len(claim) < 10:
            errors.append(f"{sid}: suspicion claim too short (<10 chars)")
        if len(proof) < 8:
            errors.append(f"{sid}: missing concrete command/file/screenshot proof")
        if result not in {"holds", "broken"}:
            errors.append(f"{sid}: invalid result '{result}' (expected holds|broken)")
        elif result == "broken":
            broken_ids.add(sid)

    fixes = payload.get("fixes", {})
    if not isinstance(fixes, dict):
        errors.append("'fixes' must map broken suspicion IDs to commit/file/command proof")
        fixes = {}
    for bid in sorted(broken_ids):
        fix_proof = str(fixes.get(bid, "")).strip()
        if len(fix_proof) < 8:
            errors.append(f"broken suspicion {bid} missing verified fix entry")

    verdict = str(payload.get("verdict", "")).strip().lower()
    if verdict not in {"holds", "fixed"}:
        errors.append(f"invalid verdict '{verdict}' (expected holds|fixed)")
    elif verdict == "holds":
        if broken_ids:
            errors.append("verdict cannot be 'holds' when broken suspicions exist; mark 'fixed' after remediation")
        recheck = payload.get("recheck")
        if not isinstance(recheck, dict):
            errors.append("clean 'holds' result is suspect and requires mandatory 'recheck' block from a second seat")
        else:
            r_seat = str(recheck.get("seat", "")).strip()
            r_items = recheck.get("suspicions", [])
            if len(r_seat) < 8 or r_seat.lower() == seat.lower():
                errors.append("recheck seat must be present and distinct from initial seat")
            if not isinstance(r_items, list) or len(r_items) < 3:
                errors.append("recheck requires >= 3 harder edge suspicions")

    rejections = payload.get("rejections", [])
    total_findings = int(payload.get("total_findings", len(rejections)))
    if isinstance(rejections, list) and rejections:
        for idx, rej in enumerate(rejections, start=1):
            steelman = str(rej.get("steelman_case", "")).strip()
            disproof = str(rej.get("disproof_evidence", "")).strip()
            if len(steelman) < 12 or len(disproof) < 8:
                errors.append(f"rejection #{idx}: requires both steelman_case and disproof_evidence")
        if total_findings > 0 and (len(rejections) / total_findings) > (1.0 / 3.0):
            warnings.append(
                f"high rejection ratio ({len(rejections)}/{total_findings} > 33%): re-audit rejected findings for confirmation bias"
            )

    return {"passed": len(errors) == 0, "errors": errors, "warnings": warnings}


def run_self_test() -> int:
    valid_clean = {
        "seat": "staff engineer paged at 03:00 who did not write this",
        "suspicions": [
            {"id": f"S{i}", "claim": f"Edge condition #{i} mutates shared state unexpectedly", "proof": f"pytest tests/test_case_{i}.py exit 0", "result": "holds"}
            for i in range(1, 6)
        ],
        "fixes": {},
        "verdict": "holds",
        "recheck": {
            "seat": "adversarial QA tester paid per escaped defect",
            "suspicions": [
                {"id": f"R{i}", "claim": f"Boundary replay input #{i} triggers race", "proof": f"race-check #{i} clean", "result": "holds"}
                for i in range(1, 4)
            ],
        },
        "total_findings": 3,
        "rejections": [
            {"steelman_case": "Retry could duplicate ledger write on timeout", "disproof_evidence": "idempotency key constraint verified at db/tx.py:44"}
        ],
    }
    res_ok = audit_solo_challenge(valid_clean)
    assert res_ok["passed"] is True and not res_ok["warnings"], res_ok

    missing_recheck = {**valid_clean, "recheck": None}
    res_bad = audit_solo_challenge(missing_recheck)
    assert res_bad["passed"] is False and any("recheck" in e for e in res_bad["errors"]), res_bad

    same_seat = {**valid_clean, "recheck": {**valid_clean["recheck"], "seat": valid_clean["seat"]}}
    res_seat = audit_solo_challenge(same_seat)
    assert res_seat["passed"] is False, res_seat

    high_rej = {
        **valid_clean,
        "total_findings": 3,
        "rejections": [
            {"steelman_case": "Valid counter-argument one exists", "disproof_evidence": "src/a.py:10"},
            {"steelman_case": "Valid counter-argument two exists", "disproof_evidence": "src/b.py:22"},
        ],
    }
    res_warn = audit_solo_challenge(high_rej)
    assert res_warn["passed"] is True and len(res_warn["warnings"]) == 1, res_warn

    print("audit_solo_challenge.py --self-test PASSED (5+ suspicions, distinct-seat recheck, steelman + 1/3 ratio check)")
    return 0


def main() -> int:
    parser = argparse.ArgumentParser(description="Validate single-model solo self-challenge review artifacts.")
    parser.add_argument("payload", nargs="?", type=Path, help="JSON solo-challenge record.")
    parser.add_argument("--self-test", action="store_true", help="Run built-in self-verification suite.")
    args = parser.parse_args()

    if args.self_test:
        return run_self_test()
    if args.payload is None:
        parser.print_help()
        return 2
    res = audit_solo_challenge(json.loads(args.payload.read_text(encoding="utf-8")))
    print(json.dumps(res, indent=2))
    return 0 if res["passed"] else 1


if __name__ == "__main__":
    sys.exit(main())
