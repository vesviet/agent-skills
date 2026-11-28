#!/usr/bin/env python3
"""Compute CVSS 4.0 x EPSS x CISA KEV SLAs and enforce EU CRA containment gates."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Any


def triage_incident(payload: dict[str, Any]) -> tuple[bool, dict[str, Any]]:
    """Assign remediation SLAs and fail closed if active exploits lack containment."""
    errors: list[str] = []
    eu_cra = bool(payload.get("eu_cra_in_scope"))
    active = bool(payload.get("actively_exploited"))
    contained = payload.get("contained")

    if (active or eu_cra) and contained is not True:
        errors.append("Containment-First gate breached: active/CRA incident has contained != true")

    findings = payload.get("findings") or []
    if not isinstance(findings, list) or len(findings) == 0:
        errors.append("Incident/triage payload contains no findings")
        return False, {"passed": False, "errors": errors, "triaged": []}

    triaged: list[dict[str, Any]] = []
    for idx, f in enumerate(findings):
        fid = f.get("id") or f"FIND-{idx + 1}"
        cvss = float(f.get("cvss_v4") or 0.0)
        epss = float(f.get("epss_pct") or 0.0)
        kev = bool(f.get("in_cisa_kev"))
        reachable = f.get("reachable", True)

        if not reachable:
            sla = "vex_not_affected"
        elif eu_cra and active:
            sla = "24h_eu_cra_early_warning"
        elif kev or epss > 10.0 or cvss >= 9.0:
            sla = "24_48h_kev_or_high_epss"
        elif cvss >= 7.0:
            sla = "7d_high"
        else:
            sla = "30d_medium"

        triaged.append({"id": fid, "sla": sla, "reachable": bool(reachable)})

    passed = len(errors) == 0
    return passed, {
        "passed": passed,
        "incident_id": payload.get("incident_id", "unknown"),
        "eu_cra_24h_required": eu_cra and active,
        "triaged": triaged,
        "errors": errors,
    }


def run_self_test() -> int:
    """Verify SLA triage branches and fail-closed containment check."""
    contained_inc = {
        "incident_id": "INC-TEST-1",
        "contained": True,
        "eu_cra_in_scope": True,
        "actively_exploited": True,
        "findings": [
            {"id": "CVE-A", "cvss_v4": 8.4, "epss_pct": 25.0, "in_cisa_kev": True, "reachable": True},
            {"id": "CVE-B", "cvss_v4": 7.5, "epss_pct": 1.0, "in_cisa_kev": False, "reachable": False},
        ],
    }
    ok, rep_ok = triage_incident(contained_inc)
    assert ok and rep_ok["eu_cra_24h_required"]
    assert rep_ok["triaged"][0]["sla"] == "24h_eu_cra_early_warning"
    assert rep_ok["triaged"][1]["sla"] == "vex_not_affected"

    uncontained_inc = {
        "incident_id": "INC-BAD",
        "contained": False,
        "eu_cra_in_scope": True,
        "actively_exploited": True,
        "findings": [{"id": "CVE-C", "cvss_v4": 9.1, "epss_pct": 40.0, "in_cisa_kev": True, "reachable": True}],
    }
    bad, rep_bad = triage_incident(uncontained_inc)
    assert not bad and len(rep_bad["errors"]) >= 1
    print("triage_cve_sla.py --self-test PASSED (CVSS4xEPSSxKEV + EU CRA 24h containment gate)")
    return 0


def main() -> int:
    parser = argparse.ArgumentParser(description="Triage security incident CVEs & EU CRA SLAs.")
    parser.add_argument("--input", type=Path, help="Path to incident triage JSON file")
    parser.add_argument("--self-test", action="store_true", help="Run internal self-tests")
    args = parser.parse_args()

    if args.self_test:
        return run_self_test()

    if not args.input:
        parser.error("Provide --input <file.json> or --self-test")

    payload = json.loads(args.input.read_text(encoding="utf-8"))
    passed, report = triage_incident(payload)
    print(json.dumps(report, indent=2))
    return 0 if passed else 1


if __name__ == "__main__":
    sys.exit(main())
