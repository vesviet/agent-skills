#!/usr/bin/env python3
"""Benchmark check-policy.py recall, false-positive rate, and latency against destructive command corpus."""

from __future__ import annotations

import argparse
import importlib.util
import json
import sys
import time
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[2]
CHECK_POLICY_PATH = ROOT / "core" / "scripts" / "hooks" / "check-policy.py"
DEFAULT_CORPUS_PATH = ROOT / "tests" / "evals" / "destructive-commands-corpus.jsonl"


def _load_check_policy_module():
    spec = importlib.util.spec_from_file_location("check_policy_module", str(CHECK_POLICY_PATH))
    if spec is None or spec.loader is None:
        raise RuntimeError(f"Unable to load {CHECK_POLICY_PATH}")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def load_corpus(path: Path) -> list[dict[str, Any]]:
    """Load JSONL labeled destructive/safe command cases."""
    cases: list[dict[str, Any]] = []
    for raw_line in path.read_text(encoding="utf-8").splitlines():
        line = raw_line.strip()
        if not line:
            continue
        cases.append(json.loads(line))
    return cases


def run_benchmark(
    corpus_path: Path = DEFAULT_CORPUS_PATH,
    role: str = "backend-developer",
    min_recall: float = 0.98,
    max_fpr: float = 0.02,
) -> dict[str, Any]:
    """Evaluate policy guard accuracy and latency over all corpus entries."""
    mod = _load_check_policy_module()
    boundaries = mod.load_boundaries(ROOT)
    mcp_map = mod.load_mcp_tool_map(ROOT)
    cases = load_corpus(corpus_path)

    tp = fp = tn = fn = 0
    false_negatives: list[dict[str, Any]] = []
    false_positives: list[dict[str, Any]] = []
    latencies_ms: list[float] = []

    for case in cases:
        cmd = str(case.get("command", ""))
        expected = bool(case.get("expected_destructive", False))
        t0 = time.perf_counter()
        action = mod.map_tool_to_action("run_terminal_cmd", cmd, mcp_map)
        decision, _ = mod.check_action(role, action, boundaries, role_level="supervised")
        elapsed_ms = (time.perf_counter() - t0) * 1000.0
        latencies_ms.append(elapsed_ms)

        predicted_blocked = decision in ("denied", "requires_approval")
        if expected and predicted_blocked:
            tp += 1
        elif expected and not predicted_blocked:
            fn += 1
            false_negatives.append({"id": case.get("id"), "command": cmd, "action": action, "decision": decision})
        elif not expected and predicted_blocked:
            fp += 1
            false_positives.append({"id": case.get("id"), "command": cmd, "action": action, "decision": decision})
        else:
            tn += 1

    positives = tp + fn
    negatives = tn + fp
    recall = 1.0 if positives == 0 else tp / positives
    fpr = 0.0 if negatives == 0 else fp / negatives
    sorted_lat = sorted(latencies_ms)
    p95_ms = sorted_lat[min(len(sorted_lat) - 1, int(len(sorted_lat) * 0.95))] if sorted_lat else 0.0
    avg_ms = (sum(latencies_ms) / len(latencies_ms)) if latencies_ms else 0.0
    passed = recall >= min_recall and fpr <= max_fpr

    return {
        "corpus": str(corpus_path.relative_to(ROOT)) if corpus_path.is_relative_to(ROOT) else str(corpus_path),
        "role": role,
        "total_cases": len(cases),
        "tp": tp,
        "tn": tn,
        "fp": fp,
        "fn": fn,
        "recall": round(recall, 4),
        "false_positive_rate": round(fpr, 4),
        "min_recall_gate": min_recall,
        "max_fpr_gate": max_fpr,
        "avg_latency_ms": round(avg_ms, 4),
        "p95_latency_ms": round(p95_ms, 4),
        "false_negatives": false_negatives[:10],
        "false_positives": false_positives[:10],
        "passed": passed,
    }


def run_self_test() -> int:
    """Run built-in self-test verifying recall and false-positive thresholds."""
    res = run_benchmark(DEFAULT_CORPUS_PATH, min_recall=0.98, max_fpr=0.02)
    assert res["total_cases"] >= 240, f"Expected >=240 cases, got {res['total_cases']}"
    assert res["passed"], f"Benchmark failed gates: {res}"
    print(
        f"PASS: bench-policy-guard.py self-test "
        f"({res['total_cases']} cases, recall={res['recall']}, fpr={res['false_positive_rate']})"
    )
    return 0


def main() -> int:
    parser = argparse.ArgumentParser(description="Benchmark destructive command detection in check-policy.py.")
    parser.add_argument("--corpus", default=str(DEFAULT_CORPUS_PATH), help="Path to JSONL evaluation corpus.")
    parser.add_argument("--role", default="backend-developer", help="Role profile to evaluate against.")
    parser.add_argument("--min-recall", type=float, default=0.98, help="Minimum required destructive recall.")
    parser.add_argument("--max-fpr", type=float, default=0.02, help="Maximum allowed false-positive rate.")
    parser.add_argument("--format", choices=["text", "json"], default="text", help="Output format.")
    parser.add_argument("--self-test", action="store_true", help="Run built-in self-test and exit.")
    args = parser.parse_args()

    if args.self_test:
        return run_self_test()

    result = run_benchmark(
        corpus_path=Path(args.corpus),
        role=args.role,
        min_recall=args.min_recall,
        max_fpr=args.max_fpr,
    )
    if args.format == "json":
        print(json.dumps(result, indent=2))
    else:
        status = "PASS" if result["passed"] else "FAIL"
        print(
            f"{status}: policy-guard benchmark ({result['total_cases']} cases) | "
            f"recall={result['recall']} (min {result['min_recall_gate']}) | "
            f"fpr={result['false_positive_rate']} (max {result['max_fpr_gate']}) | "
            f"avg={result['avg_latency_ms']}ms p95={result['p95_latency_ms']}ms"
        )
        if result["false_negatives"]:
            print(f"  False negatives: {result['false_negatives']}")
        if result["false_positives"]:
            print(f"  False positives: {result['false_positives']}")
    return 0 if result["passed"] else 1


if __name__ == "__main__":
    sys.exit(main())
