#!/usr/bin/env python3
"""Deterministic Finding Triage Gate Auditor for review-code.

Ensures every review finding has a valid disposition (accept | reject | defer),
non-empty engineering rationale, and concrete evidence for accept/reject dispositions.
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path
import sys
from typing import Any

VALID_DISPOSITIONS = {"accept", "reject", "defer"}


def audit_triage_payload(payload: dict[str, Any]) -> dict[str, Any]:
    """Validate that all review findings are explicitly and validly triaged."""
    findings = payload.get("findings")
    triages = payload.get("triages")
    if not isinstance(findings, list) or not isinstance(triages, list):
        return {
            "passed": False,
            "errors": ["payload must contain 'findings' and 'triages' lists"],
            "counts": {},
        }

    errors: list[str] = []
    expected_ids: list[str] = []
    for idx, f in enumerate(findings, start=1):
        fid = str(f.get("finding_id", "")).strip()
        if not fid:
            errors.append(f"finding #{idx} missing finding_id")
            continue
        if fid in expected_ids:
            errors.append(f"duplicate finding_id: {fid}")
            continue
        expected_ids.append(fid)

    triage_map: dict[str, dict[str, Any]] = {}
    for idx, t in enumerate(triages, start=1):
        fid = str(t.get("finding_id", "")).strip()
        if not fid:
            errors.append(f"triage #{idx} missing finding_id")
            continue
        if fid in triage_map:
            errors.append(f"duplicate triage entry for finding_id: {fid}")
            continue
        triage_map[fid] = t

    counts = {k: 0 for k in VALID_DISPOSITIONS}
    for fid in expected_ids:
        entry = triage_map.get(fid)
        if entry is None:
            errors.append(f"untriaged finding: {fid}")
            continue
        disp = str(entry.get("disposition", "")).strip().lower()
        reason = str(entry.get("reason", "")).strip()
        evidence = str(entry.get("evidence", "")).strip()
        if disp not in VALID_DISPOSITIONS:
            errors.append(f"{fid}: invalid disposition '{disp}' (expected accept|reject|defer)")
            continue
        if len(reason) < 10:
            errors.append(f"{fid}: rationale too short (< 10 chars)")
            continue
        if disp in {"accept", "reject"} and not evidence:
            errors.append(f"{fid}: disposition '{disp}' requires concrete evidence (file:line, commit, or test output)")
            continue
        if disp == "defer" and not str(entry.get("tracking_id", "")).strip() and not evidence:
            errors.append(f"{fid}: disposition 'defer' requires tracking_id or follow-up evidence")
            continue
        counts[disp] += 1

    extra = sorted(set(triage_map.keys()) - set(expected_ids))
    if extra:
        errors.append(f"orphan triage entries with no matching finding: {extra}")

    return {"passed": len(errors) == 0, "errors": errors, "counts": counts}


def run_self_test() -> int:
    valid = {
        "findings": [
            {"finding_id": "F-01", "axis": "Standards", "severity": "blocking"},
            {"finding_id": "F-02", "axis": "Spec", "severity": "important"},
            {"finding_id": "F-03", "axis": "Standards", "severity": "follow_up"},
        ],
        "triages": [
            {"finding_id": "F-01", "disposition": "accept", "reason": "Added bounds guard and unit test", "evidence": "src/auth.py:42"},
            {"finding_id": "F-02", "disposition": "reject", "reason": "Spec intentionally preserves idempotent 200 per ADR-04", "evidence": "docs/adr-04.md:19"},
            {"finding_id": "F-03", "disposition": "defer", "reason": "Split non-critical telemetry helper cleanly next sprint", "tracking_id": "TECH-118"},
        ],
    }
    res_ok = audit_triage_payload(valid)
    assert res_ok["passed"] is True and res_ok["counts"] == {"accept": 1, "reject": 1, "defer": 1}, res_ok

    untriaged = {
        "findings": valid["findings"],
        "triages": valid["triages"][:2],
    }
    res_missing = audit_triage_payload(untriaged)
    assert res_missing["passed"] is False and any("untriaged finding: F-03" in e for e in res_missing["errors"]), res_missing

    no_evidence = {
        "findings": [valid["findings"][0]],
        "triages": [{"finding_id": "F-01", "disposition": "reject", "reason": "Looks fine to me personally", "evidence": ""}],
    }
    res_no_ev = audit_triage_payload(no_evidence)
    assert res_no_ev["passed"] is False, res_no_ev

    print("audit_finding_triage.py --self-test PASSED (accept/reject/defer + untriaged & missing-evidence fail-closed)")
    return 0


def main() -> int:
    parser = argparse.ArgumentParser(description="Validate mandatory finding triage coverage for code reviews.")
    parser.add_argument("payload", nargs="?", type=Path, help="JSON file with 'findings' and 'triages' arrays.")
    parser.add_argument("--self-test", action="store_true", help="Run built-in self-verification suite.")
    args = parser.parse_args()

    if args.self_test:
        return run_self_test()
    if args.payload is None:
        parser.print_help()
        return 2
    data = json.loads(args.payload.read_text(encoding="utf-8"))
    res = audit_triage_payload(data)
    print(json.dumps(res, indent=2))
    return 0 if res["passed"] else 1


if __name__ == "__main__":
    sys.exit(main())
