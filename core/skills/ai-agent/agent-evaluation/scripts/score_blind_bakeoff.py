#!/usr/bin/env python3
"""Deterministic Blind A/B Skill Bake-Off Sign-Test & Control Scorer.

Pure-stdlib implementation of order-swapped A/B + B/A judging evaluation,
leak exclusion, control checks, exact two-sided binomial sign test, and Wilson 95% CI.
"""

from __future__ import annotations

import argparse
import json
import math
from pathlib import Path
import sys
from typing import Any


def exact_two_sided_sign_pvalue(wins_on: int, decisive_total: int) -> float:
    """Exact two-sided binomial p-value under p=0.5."""
    if decisive_total <= 0:
        return 1.0
    k = max(wins_on, decisive_total - wins_on)
    tail = sum(math.comb(decisive_total, i) for i in range(k, decisive_total + 1)) * (0.5 ** decisive_total)
    return min(1.0, 2.0 * tail)


def wilson_ci_95(wins: int, total: int) -> list[float]:
    """Wilson score 95% confidence interval [low, high]."""
    if total <= 0:
        return [0.0, 1.0]
    z = 1.959963984540054
    p = wins / total
    denom = 1.0 + (z * z) / total
    center = (p + (z * z) / (2.0 * total)) / denom
    half = (z * math.sqrt((p * (1.0 - p) + (z * z) / (4.0 * total)) / total)) / denom
    return [round(max(0.0, center - half), 4), round(min(1.0, center + half), 4)]


def score_bakeoff(payload: dict[str, Any]) -> dict[str, Any]:
    """Score blind A/B pairs deterministically and withhold 'ahead' unless all confirmatory gates pass."""
    pairs = payload.get("pairs", [])
    controls = payload.get("controls", {})
    reasons_withheld: list[str] = []

    if not controls.get("planted_control_passed", False):
        reasons_withheld.append("planted_control failed")
    if not controls.get("identical_control_passed", False):
        reasons_withheld.append("identical_control failed")
    if not payload.get("receipts_verified", True):
        reasons_withheld.append("model execution receipts incomplete or mismatched")
    if not payload.get("protocol_frozen", True):
        reasons_withheld.append("protocol hash modified after run start (exploratory only)")

    leaked_excluded = 0
    flips = 0
    wins_on = 0
    wins_off = 0
    ties = 0

    for pair in pairs:
        if pair.get("leaked_label", False):
            leaked_excluded += 1
            continue
        ab = pair.get("order_ab")
        ba = pair.get("order_ba")
        if ab == "skill-on" and ba == "skill-on":
            wins_on += 1
        elif ab == "skill-off" and ba == "skill-off":
            wins_off += 1
        else:
            ties += 1
            if ab in {"skill-on", "skill-off"} and ba in {"skill-on", "skill-off"} and ab != ba:
                flips += 1

    decisive = wins_on + wins_off
    p_value = round(exact_two_sided_sign_pvalue(wins_on, decisive), 6)
    ci95 = wilson_ci_95(wins_on, decisive)

    if decisive < 6:
        reasons_withheld.append(f"fewer than 6 decisive pairs ({decisive})")
    elif p_value >= 0.05:
        reasons_withheld.append(f"exact sign test not significant (p={p_value} >= 0.05)")
    elif wins_on <= wins_off:
        reasons_withheld.append(f"skill-on did not lead ({wins_on} vs {wins_off})")

    verdict = "ahead" if not reasons_withheld else "not shown"
    return {
        "verdict": verdict,
        "wins_on": wins_on,
        "wins_off": wins_off,
        "decisive_pairs": decisive,
        "ties": ties,
        "flips": flips,
        "leaked_pairs_excluded": leaked_excluded,
        "p_value": p_value,
        "wilson_95_ci": ci95,
        "reasons_withheld": reasons_withheld,
    }


def _make_pairs(on_count: int, off_count: int, leaked_on: int = 0) -> list[dict[str, Any]]:
    rows = [{"order_ab": "skill-on", "order_ba": "skill-on", "leaked_label": False} for _ in range(on_count)]
    rows += [{"order_ab": "skill-off", "order_ba": "skill-off", "leaked_label": False} for _ in range(off_count)]
    rows += [{"order_ab": "skill-on", "order_ba": "skill-on", "leaked_label": True} for _ in range(leaked_on)]
    return rows


def run_self_test() -> int:
    # 1. Significant sweep (9 wins vs 1 loss, p ~ 0.0215) + clean controls -> ahead
    res_ahead = score_bakeoff({
        "controls": {"planted_control_passed": True, "identical_control_passed": True},
        "receipts_verified": True,
        "protocol_frozen": True,
        "pairs": _make_pairs(9, 1) + [{"order_ab": "skill-on", "order_ba": "skill-off", "leaked_label": False}],
    })
    assert res_ahead["verdict"] == "ahead" and res_ahead["flips"] == 1 and res_ahead["p_value"] < 0.05, res_ahead

    # 2. Underpowered 5-0 sweep (p = 0.0625) -> not shown
    res_n5 = score_bakeoff({
        "controls": {"planted_control_passed": True, "identical_control_passed": True},
        "pairs": _make_pairs(5, 0),
    })
    assert res_n5["verdict"] == "not shown" and abs(res_n5["p_value"] - 0.0625) < 1e-6, res_n5

    # 3. 12-2 overall but 5 leaked skill-on pairs set aside -> drops to 7-2 (p=0.179688) -> not shown
    res_leak = score_bakeoff({
        "controls": {"planted_control_passed": True, "identical_control_passed": True},
        "pairs": _make_pairs(7, 2, leaked_on=5),
    })
    assert res_leak["verdict"] == "not shown" and res_leak["decisive_pairs"] == 9 and res_leak["leaked_pairs_excluded"] == 5, res_leak

    # 4. Failed judge control -> not shown even with 10-0
    res_ctrl = score_bakeoff({
        "controls": {"planted_control_passed": False, "identical_control_passed": True},
        "pairs": _make_pairs(10, 0),
    })
    assert res_ctrl["verdict"] == "not shown" and "planted_control failed" in res_ctrl["reasons_withheld"], res_ctrl

    print("score_blind_bakeoff.py --self-test PASSED (sign-test ahead, n=5 refusal, leak exclusion 12-2->7-2, control gate)")
    return 0


def main() -> int:
    parser = argparse.ArgumentParser(description="Score blind A/B order-swapped bake-off pairs.")
    parser.add_argument("payload", nargs="?", type=Path, help="JSON file with pairs and control results.")
    parser.add_argument("--self-test", action="store_true", help="Run built-in self-verification suite.")
    args = parser.parse_args()

    if args.self_test:
        return run_self_test()
    if args.payload is None:
        parser.print_help()
        return 2
    res = score_bakeoff(json.loads(args.payload.read_text(encoding="utf-8")))
    print(json.dumps(res, indent=2))
    return 0 if res["verdict"] == "ahead" else 1


if __name__ == "__main__":
    sys.exit(main())
