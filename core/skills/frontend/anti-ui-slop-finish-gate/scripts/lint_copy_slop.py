#!/usr/bin/env python3
"""Deterministic Copy & Prose Slop Linter for anti-ui-slop-finish-gate.

Pure-stdlib scanner detecting placeholder leaks, exclamation error spam, and
AI boilerplate/inflation tells in UI copy and markdown files.
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path
import re
import sys
from typing import Any

PLACEHOLDER_PATTERNS = [
    re.compile(r"\blorem ipsum\b", re.IGNORECASE),
    re.compile(r"\bunreviewed mockup\b", re.IGNORECASE),
    re.compile(r"\b(?:tbd|todo:)\b", re.IGNORECASE),
    re.compile(r"\bcoming soon placeholder\b", re.IGNORECASE),
]

ERROR_SPAM_PATTERNS = [
    re.compile(r"\boops[!.]", re.IGNORECASE),
    re.compile(r"\bsomething went wrong!", re.IGNORECASE),
    re.compile(r"\buh oh[!.]", re.IGNORECASE),
]

AI_INFLATION_PHRASES = [
    "delve into",
    "seamless symphony",
    "testament to",
    "game-changing paradigm",
    "unlock the full potential of",
    "in today's fast-paced digital landscape",
]


def lint_lines(lines: list[str], source_name: str = "<input>") -> dict[str, Any]:
    """Scan lines for placeholder leaks, error spam, and AI inflation tells."""
    findings: list[dict[str, Any]] = []
    for lineno, raw_line in enumerate(lines, start=1):
        for pat in PLACEHOLDER_PATTERNS:
            m = pat.search(raw_line)
            if m:
                findings.append({"file": source_name, "line": lineno, "rule": "placeholder_leak", "match": m.group(0)})
        for pat in ERROR_SPAM_PATTERNS:
            m = pat.search(raw_line)
            if m:
                findings.append({"file": source_name, "line": lineno, "rule": "error_exclamation_spam", "match": m.group(0)})
        lowered = raw_line.lower()
        for phrase in AI_INFLATION_PHRASES:
            if phrase in lowered:
                findings.append({"file": source_name, "line": lineno, "rule": "ai_inflation_tell", "match": phrase})
    return {"passed": len(findings) == 0, "findings_count": len(findings), "findings": findings}


def run_self_test() -> int:
    clean = lint_lines([
        "Unable to load invoice records.",
        "Retry the request after checking your network connection.",
    ], "clean.txt")
    assert clean["passed"] is True and clean["findings_count"] == 0, clean

    sloppy = lint_lines([
        "Oops! Something went wrong!",
        "Welcome to UNREVIEWED mockup built with Lorem ipsum copy.",
        "Delve into our game-changing paradigm in today's fast-paced digital landscape.",
    ], "sloppy.txt")
    assert sloppy["passed"] is False and sloppy["findings_count"] >= 4, sloppy
    rules_hit = {f["rule"] for f in sloppy["findings"]}
    assert rules_hit == {"placeholder_leak", "error_exclamation_spam", "ai_inflation_tell"}, rules_hit

    print("lint_copy_slop.py --self-test PASSED (clean text + placeholder, exclamation-spam, and inflation detection)")
    return 0


def main() -> int:
    parser = argparse.ArgumentParser(description="Lint UI copy and docs for placeholders, error spam, and AI slop tells.")
    parser.add_argument("target", nargs="?", type=Path, help="File path to lint.")
    parser.add_argument("--self-test", action="store_true", help="Run built-in self-verification suite.")
    args = parser.parse_args()

    if args.self_test:
        return run_self_test()
    if args.target is None:
        parser.print_help()
        return 2
    res = lint_lines(args.target.read_text(encoding="utf-8").splitlines(), str(args.target))
    print(json.dumps(res, indent=2))
    return 0 if res["passed"] else 1


if __name__ == "__main__":
    sys.exit(main())
