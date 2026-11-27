#!/usr/bin/env python3
"""Check refactor slice blast radius and ensure test coverage accompanies production moves."""

from __future__ import annotations

import argparse
import sys


def assess_refactor_slice(
    prod_files_changed: list[str],
    test_files_changed: list[str],
    *,
    max_prod_files: int = 12,
    includes_behavior_fix: bool = False,
) -> list[str]:
    errors: list[str] = []
    if len(prod_files_changed) > max_prod_files:
        errors.append(
            f"Blast radius exceeded: {len(prod_files_changed)} prod files > limit {max_prod_files}; split into smaller slices."
        )
    if prod_files_changed and not test_files_changed:
        errors.append("No characterization or regression tests modified alongside refactored production files.")
    if includes_behavior_fix:
        errors.append("Behavior bug fixes must be separated from structural refactors.")
    return errors


def run_self_test() -> int:
    ok = assess_refactor_slice(["src/billing/core.py"], ["tests/test_billing_char.py"])
    assert ok == [], f"Expected clean slice, got {ok}"

    no_tests = assess_refactor_slice(["src/billing/core.py"], [])
    assert len(no_tests) == 1
    too_big = assess_refactor_slice([f"src/m{i}.py" for i in range(15)], ["tests/t.py"])
    assert len(too_big) == 1
    mixed = assess_refactor_slice(["src/a.py"], ["tests/t.py"], includes_behavior_fix=True)
    assert len(mixed) == 1
    print("check_refactor_blast_radius self-test PASSED")
    return 0


def main() -> int:
    parser = argparse.ArgumentParser(description="Validate refactor slice blast radius constraints.")
    parser.add_argument("--self-test", action="store_true")
    parser.add_argument("--prod", nargs="*", default=[])
    parser.add_argument("--tests", nargs="*", default=[])
    parser.add_argument("--max-files", type=int, default=12)
    args = parser.parse_args()

    if args.self_test:
        return run_self_test()
    errs = assess_refactor_slice(args.prod, args.tests, max_prod_files=args.max_files)
    if errs:
        for e in errs:
            print(f"ERROR: {e}", file=sys.stderr)
        return 1
    print("OK: refactor blast radius within threshold")
    return 0


if __name__ == "__main__":
    sys.exit(main())
