#!/usr/bin/env python3
"""Audit Product Backlog / Sprint candidates against DoR, 70/30 cap, and AI probabilistic rules."""

from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path
from typing import Any

MAX_SLICE_DAYS = 3.0
MAX_ROADMAP_PCT = 70.0


def _has_chained_when(when_text: str) -> bool:
    return bool(re.search(r"\b(?:and|then)\b", when_text.lower()))


def audit_backlog_pack(payload: dict[str, Any]) -> tuple[bool, dict[str, Any]]:
    """Validate sprint goal, 70/30 capacity cap, and per-ticket DoR invariants."""
    errors: list[str] = []

    sprint_goal = str(payload.get("sprint_goal", "")).strip()
    if len(sprint_goal) < 12:
        errors.append("Missing coherent sprint_goal (>= 12 chars) [SPRINT-GOAL-LOCK]")

    cap = payload.get("capacity") or {}
    roadmap_pct = cap.get("roadmap_pct")
    if roadmap_pct is None or float(roadmap_pct) > MAX_ROADMAP_PCT:
        errors.append(
            f"capacity.roadmap_pct={roadmap_pct!r} exceeds 70% cap (must protect >= 30% bugs/context debt)"
        )

    tickets = payload.get("tickets")
    if not isinstance(tickets, list) or len(tickets) == 0:
        errors.append("No tickets supplied for backlog readiness audit")
        return False, {"passed": False, "errors": errors, "checked_tickets": 0}

    for idx, t in enumerate(tickets):
        tid = t.get("ticket_id") or f"TICKET-{idx + 1}"
        for field in ("title", "business_value", "preserved_behavior"):
            if not str(t.get(field, "")).strip():
                errors.append(f"{tid}: missing required DoR field '{field}'")

        if t.get("vertical_slice") is not True:
            errors.append(f"{tid}: vertical_slice must be true (horizontal slicing rejected)")

        est = t.get("estimated_days")
        if est is None or float(est) <= 0 or float(est) > MAX_SLICE_DAYS:
            errors.append(f"{tid}: estimated_days={est!r} outside (0, {MAX_SLICE_DAYS}] SPIDR slice bound")

        acs = t.get("acceptance_criteria") or []
        if not isinstance(acs, list) or len(acs) == 0:
            errors.append(f"{tid}: empty acceptance_criteria")
        else:
            for a_idx, ac in enumerate(acs):
                when = str(ac.get("when", "")).strip()
                then = str(ac.get("then", "")).strip()
                if not when or not then:
                    errors.append(f"{tid}.AC[{a_idx}]: requires both 'when' and 'then'")
                elif _has_chained_when(when):
                    errors.append(
                        f"{tid}.AC[{a_idx}]: chained 'when' violates Single-Action Invariant ({when!r})"
                    )

        ai = t.get("ai_feature")
        if isinstance(ai, dict) and ai:
            for ai_req in ("eval_dataset_ref", "probabilistic_threshold", "hitl_trigger", "fallback_behavior"):
                if not str(ai.get(ai_req, "")).strip():
                    errors.append(f"{tid}.ai_feature: missing mandatory '{ai_req}'")

    passed = len(errors) == 0
    return passed, {
        "passed": passed,
        "sprint_goal": sprint_goal,
        "checked_tickets": len(tickets),
        "errors": errors,
    }


def run_self_test() -> int:
    """Verify valid backlog pass and invalid DoR/AI/capacity rejection."""
    valid_pack = {
        "sprint_goal": "Ship safe invoice categorization with deterministic fallback",
        "capacity": {"roadmap_pct": 65, "hygiene_pct": 35},
        "tickets": [
            {
                "ticket_id": "FT-101",
                "title": "Classify inbound invoices with confidence routing",
                "business_value": "As AP Lead, I want invoices pre-tagged so review time drops 35%.",
                "estimated_days": 2.0,
                "vertical_slice": True,
                "preserved_behavior": "Manual ledger posting approval remains required.",
                "ai_feature": {
                    "eval_dataset_ref": "evals/golden/invoices-v1.json",
                    "probabilistic_threshold": "precision >= 0.92 across 120 cases",
                    "hitl_trigger": "confidence < 0.88",
                    "fallback_behavior": "Queue for manual AP clerk triage",
                },
                "acceptance_criteria": [
                    {
                        "scenario": "Auto-classify standard invoice",
                        "when": "The classifier evaluates the uploaded PDF",
                        "then": "Category is assigned and audit trail logs confidence",
                    }
                ],
            }
        ],
    }
    ok, rep_ok = audit_backlog_pack(valid_pack)
    assert ok and rep_ok["checked_tickets"] == 1, f"Expected valid backlog pass, got {rep_ok}"

    bad_pack = {
        "sprint_goal": "Misc fixes",
        "capacity": {"roadmap_pct": 90, "hygiene_pct": 10},
        "tickets": [
            {
                "ticket_id": "FT-BAD",
                "title": "Build AI bot and DB schema",
                "business_value": "",
                "estimated_days": 8.0,
                "vertical_slice": False,
                "preserved_behavior": "",
                "ai_feature": {"eval_dataset_ref": "evals/x.json"},
                "acceptance_criteria": [
                    {"scenario": "Chained", "when": "User clicks and confirms order", "then": "Done"}
                ],
            }
        ],
    }
    bad, rep_bad = audit_backlog_pack(bad_pack)
    assert not bad and len(rep_bad["errors"]) >= 6, f"Expected fail-closed rejection, got {rep_bad}"
    print("audit_backlog_readiness.py --self-test PASSED (verified pass & DoR/AI/70-30 fail-closed)")
    return 0


def main() -> int:
    parser = argparse.ArgumentParser(description="Audit Product Backlog DoR readiness.")
    parser.add_argument("--input", type=Path, help="Path to backlog pack JSON file")
    parser.add_argument("--self-test", action="store_true", help="Run internal self-tests")
    args = parser.parse_args()

    if args.self_test:
        return run_self_test()

    if not args.input:
        parser.error("Provide --input <file.json> or --self-test")

    payload = json.loads(args.input.read_text(encoding="utf-8"))
    passed, report = audit_backlog_pack(payload)
    print(json.dumps(report, indent=2))
    return 0 if passed else 1


if __name__ == "__main__":
    sys.exit(main())
