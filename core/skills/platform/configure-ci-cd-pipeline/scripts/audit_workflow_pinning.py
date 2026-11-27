#!/usr/bin/env python3
"""Static linter for GitHub Actions workflows: SHA pinning, minimal permissions, and pwn-request safety."""

from __future__ import annotations

import argparse
import re
import sys
from pathlib import Path

USES_RE = re.compile(r"^\s*(?:-\s*)?uses:\s*([^\s#]+)", re.M)
SHA_REF_RE = re.compile(r"@[0-9a-f]{40}$")
UNSAFE_INTERP_RE = re.compile(r"\$\{\{\s*github\.event\.(?:issue|pull_request|comment|head_commit)\.")


def audit_workflow_yaml(text: str) -> list[str]:
    """Return list of CI supply-chain or injection issues found in workflow text."""
    errors: list[str] = []
    if not re.search(r"(?m)^permissions:\s*", text):
        errors.append("Missing top-level least-privilege 'permissions:' declaration.")

    for match in USES_RE.finditer(text):
        ref = match.group(1).strip().strip("\"'")
        if ref.startswith("./") or ref.startswith("docker://"):
            continue
        if not SHA_REF_RE.search(ref):
            errors.append(f"Action not pinned to 40-char commit SHA: {ref}")

    if "pull_request_target" in text and "pull_request.head" in text:
        errors.append("Critical pwn-request trap: pull_request_target checks out untrusted pull_request.head.")

    if UNSAFE_INTERP_RE.search(text):
        # Flag direct event payload interpolation in run lines
        for line in text.splitlines():
            stripped = line.strip()
            if UNSAFE_INTERP_RE.search(stripped) and not stripped.startswith(("if:", "env:", "#")):
                if any(k in stripped for k in ("run:", "echo ", "python ", "bash ")):
                    errors.append(f"Potential shell injection via untrusted github.event interpolation: {stripped}")
    return errors


def run_self_test() -> int:
    ex = Path(__file__).resolve().parent.parent / "examples" / "hardened-ci-matrix-workflow.yml"
    good = ex.read_text(encoding="utf-8")
    assert audit_workflow_yaml(good) == [], f"Example workflow failed audit: {audit_workflow_yaml(good)}"

    bad = "on: [pull_request_target]\njobs:\n  b:\n    steps:\n      - uses: actions/checkout@v4\n      - run: echo ${{ github.event.pull_request.title }}\n"
    errs = audit_workflow_yaml(bad)
    assert len(errs) >= 3, f"Expected >= 3 violations on insecure workflow, got {errs}"
    print("audit_workflow_pinning self-test PASSED")
    return 0


def main() -> int:
    parser = argparse.ArgumentParser(description="Audit GitHub Actions workflow pinning and permissions.")
    parser.add_argument("path", nargs="?", help="Path to workflow YAML file")
    parser.add_argument("--self-test", action="store_true")
    args = parser.parse_args()

    if args.self_test:
        return run_self_test()
    if not args.path:
        parser.error("Provide workflow YAML path or --self-test")
    errs = audit_workflow_yaml(Path(args.path).read_text(encoding="utf-8"))
    if errs:
        for e in errs:
            print(f"ERROR: {e}", file=sys.stderr)
        return 1
    print(f"OK: {args.path}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
