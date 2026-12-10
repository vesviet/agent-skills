#!/usr/bin/env python3
"""Rule-based compressor for verbose test, lint, and git diff outputs."""

from __future__ import annotations

import argparse
import hashlib
import json
import re
import sys
from pathlib import Path
from typing import Any

FAILURE_KEYWORDS = re.compile(
    r"(\bERROR\b|\bFAILED\b|\bFAIL\b|\bAssertionError\b|\bTraceback\b|\bException\b|"
    r"\bpanic:\b|not ok\b|\bERR!\b|error\[E\d+\]|^\s*E\s+)",
    re.IGNORECASE,
)


def _detect_format(text: str, fmt: str) -> str:
    """Auto-detect tool output format when --format=auto is supplied."""
    if fmt != "auto":
        return fmt
    if "diff --git " in text or re.search(r"(?m)^---\s+[ab]/", text):
        return "git-diff"
    if re.search(r"(?m)^TAP version \d+|^not ok \d+|^ok \d+|ℹ tests \d+", text):
        return "node-test"
    if re.search(r"(?m)^FAIL\s+\S+|^---\s+FAIL:|^=== RUN\s+", text):
        return "go-test"
    if re.search(r"(?m)^test result:|^running \d+ tests?", text):
        return "cargo"
    if re.search(r"(?m)^Test Suites:|^Tests:\s+\d+", text):
        return "jest"
    if (
        "pytest" in text.lower()
        or re.search(r"(?m)=+\s+\d+\s+(?:passed|failed)", text)
        or re.search(r"(?m)^\S+\.py::\S+\s+(?:PASSED|FAILED|ERROR|SKIPPED)", text)
        or "FAILURES" in text
    ):
        return "pytest"
    return "generic"


def _extract_failure_blocks(lines: list[str], context_before: int = 1, context_after: int = 3) -> list[str]:
    """Preserve exact failure lines plus surrounding stacktrace lines."""
    keep_indices: set[int] = set()
    for idx, line in enumerate(lines):
        if FAILURE_KEYWORDS.search(line):
            for offset in range(-context_before, context_after + 1):
                pos = idx + offset
                if 0 <= pos < len(lines):
                    keep_indices.add(pos)
    return [lines[i] for i in sorted(keep_indices)]


def _compress_git_diff(lines: list[str], max_lines: int) -> list[str]:
    """Keep file headers, hunk headers, added/deleted counts, and truncated hunks."""
    out: list[str] = []
    current_file = ""
    adds = 0
    dels = 0
    for line in lines:
        if line.startswith("diff --git "):
            if current_file:
                out.append(f"  summary {current_file}: +{adds} -{dels}")
            current_file = line.split(" b/", 1)[-1]
            adds = 0
            dels = 0
            out.append(line)
        elif line.startswith("@@ ") or line.startswith("+++ ") or line.startswith("--- "):
            out.append(line)
        elif line.startswith("+") and not line.startswith("+++"):
            adds += 1
        elif line.startswith("-") and not line.startswith("---"):
            dels += 1
    if current_file:
        out.append(f"  summary {current_file}: +{adds} -{dels}")
    return out[:max_lines] if out else lines[:max_lines]


SUMMARY_LINE_RE = re.compile(
    r"(?:=+\s+\d+\s+(?:passed|failed|skipped|error)"
    r"|^\s*\d+\s+passed\b"
    r"|^\s*(?:Test Suites:|Tests:|Snapshots:|Time:|test result:|PASS\b|FAIL\t|ok\s+\S+)"
    r"|ℹ\s+(?:tests|suites|pass|fail|duration_ms))",
    re.IGNORECASE,
)


def compress_output(
    raw_text: str,
    fmt: str = "auto",
    max_lines: int = 40,
    spill_dir: Path | None = None,
) -> dict[str, Any]:
    """Compress verbose stdout while preserving failure details and optional full-log spillover."""
    detected = _detect_format(raw_text, fmt)
    lines = raw_text.splitlines()
    raw_bytes = len(raw_text.encode("utf-8"))
    spill_path: str | None = None

    if spill_dir is not None and len(lines) > max_lines:
        spill_dir.mkdir(parents=True, exist_ok=True)
        digest = hashlib.sha256(raw_text.encode("utf-8")).hexdigest()[:12]
        target = spill_dir / f"tool-output-{detected}-{digest}.log"
        target.write_text(raw_text, encoding="utf-8")
        spill_path = str(target)

    if detected == "git-diff":
        kept = _compress_git_diff(lines, max_lines)
    else:
        summary_lines = [line for line in lines if SUMMARY_LINE_RE.search(line)]
        tail_cap = min(5, max(1, max_lines // 4)) if summary_lines and max_lines > 0 else 0
        tail_summary: list[str] = []
        seen_tail: set[str] = set()
        for item in summary_lines[-tail_cap:] if tail_cap else []:
            if item not in seen_tail:
                seen_tail.add(item)
                tail_summary.append(item)

        failure_lines = _extract_failure_blocks(lines)
        body_budget = max(0, max_lines - len(tail_summary))
        body: list[str] = []
        seen_body: set[str] = set()
        for item in failure_lines:
            if item not in seen_body and item not in seen_tail:
                seen_body.add(item)
                body.append(item)

        if not body and not tail_summary:
            head_count = max(1, max_lines // 2)
            tail_count = max(1, max_lines - head_count - 1)
            if len(lines) > max_lines:
                omitted = len(lines) - head_count - tail_count
                kept = (lines[:head_count] + [f"... [{omitted} lines omitted] ..."] + lines[-tail_count:])[:max_lines]
            else:
                kept = lines[:max_lines]
        elif not body and tail_summary:
            if len(lines) <= max_lines:
                kept = list(lines)
            else:
                context_budget = max(0, body_budget - 1)
                context_head = [line for line in lines[:context_budget] if line not in seen_tail]
                kept = (context_head + tail_summary)[:max_lines]
        else:
            kept = (body[:body_budget] + tail_summary)[:max_lines]

    compressed_text = "\n".join(kept)
    if spill_path:
        compressed_text += f"\n[full raw log: {spill_path}]"
    compressed_bytes = len(compressed_text.encode("utf-8"))
    reduction = 0.0 if raw_bytes == 0 else round(max(0.0, 1.0 - (compressed_bytes / raw_bytes)) * 100.0, 2)

    return {
        "format": detected,
        "raw_lines": len(lines),
        "compressed_lines": len(kept),
        "raw_bytes": raw_bytes,
        "compressed_bytes": compressed_bytes,
        "reduction_pct": reduction,
        "spill_path": spill_path,
        "compressed_text": compressed_text,
    }


def run_self_test() -> int:
    """Run offline self-test verifying compression, failure preservation, and spillover."""
    import tempfile

    noisy_lines = [f"tests/test_sample_{i}.py::test_case_{i} PASSED" for i in range(120)]
    noisy_lines.insert(55, "FAILED tests/test_auth.py::test_token_expiry - AssertionError: expected 401")
    noisy_lines.append("119 passed, 1 failed in 1.42s")
    raw_pytest = "\n".join(noisy_lines)

    with tempfile.TemporaryDirectory() as tmp:
        res = compress_output(raw_pytest, fmt="auto", max_lines=30, spill_dir=Path(tmp))
        assert res["format"] == "pytest"
        assert "AssertionError: expected 401" in res["compressed_text"]
        assert "119 passed, 1 failed" in res["compressed_text"]
        assert res["reduction_pct"] > 50.0
        assert res["spill_path"] and Path(res["spill_path"]).is_file()

        diff_raw = "diff --git a/app.py b/app.py\n--- a/app.py\n+++ b/app.py\n@@ -1,3 +1,4 @@\n" + "\n".join(
            f"+line_{i}" for i in range(60)
        )
        diff_res = compress_output(diff_raw, fmt="auto", max_lines=20)
        assert diff_res["format"] == "git-diff"
        assert "+60 -0" in diff_res["compressed_text"]

        all_pass_lines = [f"tests/test_{i}.py::test_ok PASSED" for i in range(60)] + ["=== 60 passed in 2.34s ==="]
        pass_res = compress_output("\n".join(all_pass_lines), fmt="auto", max_lines=20)
        assert "=== 60 passed in 2.34s ===" in pass_res["compressed_text"], pass_res

        short_pass = ["tests/test_0.py::test_ok PASSED", "=== 1 passed in 0.05s ==="]
        short_res = compress_output("\n".join(short_pass), fmt="auto", max_lines=20)
        assert short_res["compressed_text"].splitlines() == short_pass, short_res

        many_fail_lines = [f"FAILED tests/test_{i}.py::test_bad - AssertionError" for i in range(50)] + [
            "=== 0 passed, 50 failed in 5.10s ==="
        ]
        fail_res = compress_output("\n".join(many_fail_lines), fmt="auto", max_lines=20)
        assert "=== 0 passed, 50 failed in 5.10s ===" in fail_res["compressed_text"], fail_res

    print("PASS: compress-tool-output.py self-test")
    return 0


def main() -> int:
    parser = argparse.ArgumentParser(description="Compress noisy test/lint/diff output while keeping failure evidence.")
    parser.add_argument(
        "--format",
        default="auto",
        choices=["auto", "pytest", "node-test", "jest", "go-test", "cargo", "git-diff", "generic"],
        help="Input log format.",
    )
    parser.add_argument("--input", help="Optional input file path (defaults to stdin).")
    parser.add_argument("--max-lines", type=int, default=40, help="Maximum kept lines.")
    parser.add_argument("--spill-dir", help="Directory to persist raw log when truncated.")
    parser.add_argument("--json", action="store_true", help="Emit structured JSON output.")
    parser.add_argument("--self-test", action="store_true", help="Run built-in self-test and exit.")
    args = parser.parse_args()

    if args.self_test:
        return run_self_test()

    raw_text = Path(args.input).read_text(encoding="utf-8", errors="replace") if args.input else sys.stdin.read()
    spill = Path(args.spill_dir) if args.spill_dir else None
    result = compress_output(raw_text, fmt=args.format, max_lines=args.max_lines, spill_dir=spill)
    if args.json:
        print(json.dumps(result, indent=2))
    else:
        print(result["compressed_text"])
    return 0


if __name__ == "__main__":
    sys.exit(main())
