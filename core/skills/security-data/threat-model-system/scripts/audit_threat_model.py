#!/usr/bin/env python3
"""Validate shift-left STRIDE, CSA MAESTRO 7-layer, MCP Top 10, and PQC threat models."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Any

STRIDE_REQUIRED = {"S", "T", "R", "I", "D", "E"}
MAESTRO_REQUIRED = {"L1", "L2", "L3", "L4", "L5", "L6", "L7"}


def audit_threat_model(payload: dict[str, Any]) -> tuple[bool, dict[str, Any]]:
    """Verify trust boundaries, STRIDE, MAESTRO L1-L7, MCP hygiene, and owned mitigations."""
    errors: list[str] = []

    boundaries = payload.get("trust_boundaries") or []
    if not isinstance(boundaries, list) or len(boundaries) == 0:
        errors.append("Missing trust_boundaries on Data Flow Diagram [SHIFT-LEFT LOCK]")

    stride = {str(x).upper() for x in (payload.get("stride_categories_checked") or [])}
    missing_stride = sorted(STRIDE_REQUIRED - stride)
    if missing_stride:
        errors.append(f"Incomplete STRIDE analysis; missing categories: {missing_stride}")

    if payload.get("agentic") is True:
        maestro = {str(x).upper() for x in (payload.get("maestro_layers_checked") or [])}
        missing_maestro = sorted(MAESTRO_REQUIRED - maestro)
        if missing_maestro:
            errors.append(f"Incomplete CSA MAESTRO 7-layer model; missing layers: {missing_maestro}")

    for idx, srv in enumerate(payload.get("mcp_servers") or []):
        sname = srv.get("name") or f"mcp-{idx + 1}"
        for flag in ("oauth_pkce_s256", "sha_pinned", "tool_descriptions_sanitized"):
            if srv.get(flag) is not True:
                errors.append(f"MCP server '{sname}' fails security gate '{flag}' [MAESTRO-MCP10-LOCK]")

    if payload.get("cbom_pqc_hybrid_tls") is not True:
        errors.append("Missing cbom_pqc_hybrid_tls confirmation [PQC-TRANSITION LOCK]")

    threats = payload.get("threats") or []
    if not isinstance(threats, list) or len(threats) == 0:
        errors.append("Threat catalog cannot be empty")
    else:
        for t in threats:
            tid = t.get("id", "TM-?")
            sev = str(t.get("severity", "")).lower()
            if sev in {"critical", "high"}:
                if not str(t.get("mitigation", "")).strip():
                    errors.append(f"{tid}: {sev} threat lacks concrete mitigation")
                if not str(t.get("owner", "")).strip():
                    errors.append(f"{tid}: {sev} threat lacks named owner")

    passed = len(errors) == 0
    return passed, {
        "passed": passed,
        "system": payload.get("system", "unknown"),
        "threat_count": len(threats),
        "errors": errors,
    }


def run_self_test() -> int:
    """Verify compliant threat model passes and incomplete MAESTRO/MCP model fails closed."""
    valid_tm = {
        "system": "invoice-agent-v2",
        "agentic": True,
        "trust_boundaries": ["client_edge", "agent_mcp"],
        "stride_categories_checked": ["S", "T", "R", "I", "D", "E"],
        "maestro_layers_checked": ["L1", "L2", "L3", "L4", "L5", "L6", "L7"],
        "mcp_servers": [
            {"name": "ledger-mcp", "oauth_pkce_s256": True, "sha_pinned": True, "tool_descriptions_sanitized": True}
        ],
        "cbom_pqc_hybrid_tls": True,
        "threats": [
            {
                "id": "TM-01",
                "severity": "critical",
                "mitigation": "XML quarantine + read-only SQL",
                "owner": "security-engineer",
            }
        ],
    }
    ok, rep_ok = audit_threat_model(valid_tm)
    assert ok, f"Expected valid threat model pass, got {rep_ok}"

    weak_tm = {
        "system": "rogue-mcp-bot",
        "agentic": True,
        "trust_boundaries": [],
        "stride_categories_checked": ["S", "T"],
        "maestro_layers_checked": ["L1", "L2"],
        "mcp_servers": [{"name": "untrusted-mcp", "oauth_pkce_s256": False, "sha_pinned": False}],
        "cbom_pqc_hybrid_tls": False,
        "threats": [{"id": "TM-BAD", "severity": "critical", "mitigation": "", "owner": ""}],
    }
    bad, rep_bad = audit_threat_model(weak_tm)
    assert not bad and len(rep_bad["errors"]) >= 7, f"Expected fail-closed rejection, got {rep_bad}"
    print("audit_threat_model.py --self-test PASSED (verified STRIDE + MAESTRO L1-L7 + MCP10 + PQC gate)")
    return 0


def main() -> int:
    parser = argparse.ArgumentParser(description="Audit STRIDE & CSA MAESTRO 7-layer threat model.")
    parser.add_argument("--input", type=Path, help="Path to threat model JSON file")
    parser.add_argument("--self-test", action="store_true", help="Run internal self-tests")
    args = parser.parse_args()

    if args.self_test:
        return run_self_test()

    if not args.input:
        parser.error("Provide --input <file.json> or --self-test")

    payload = json.loads(args.input.read_text(encoding="utf-8"))
    passed, report = audit_threat_model(payload)
    print(json.dumps(report, indent=2))
    return 0 if passed else 1


if __name__ == "__main__":
    sys.exit(main())
