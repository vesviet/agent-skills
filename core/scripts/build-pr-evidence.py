#!/usr/bin/env python3
"""Grounded PR evidence bundle builder using pure-stdlib tokenized subprocess calls."""

from __future__ import annotations

import argparse
import datetime as dt
import hashlib
import json
import shlex
import subprocess
import sys
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[2]


def _run_tokens(tokens: list[str], cwd: Path, timeout: int = 30) -> dict[str, Any]:
    """Execute a tokenized command without shell interpolation and capture output."""
    try:
        proc = subprocess.run(
            tokens,
            cwd=str(cwd),
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            timeout=timeout,
            shell=False,
        )
        return {
            "command": " ".join(tokens),
            "exit_code": proc.returncode,
            "stdout": proc.stdout.strip(),
            "stderr": proc.stderr.strip(),
            "ok": proc.returncode == 0,
        }
    except (OSError, subprocess.SubprocessError) as exc:
        return {
            "command": " ".join(tokens),
            "exit_code": 1,
            "stdout": "",
            "stderr": str(exc),
            "ok": False,
        }


def collect_git_evidence(
    repo_root: Path,
    base_ref: str = "HEAD~1",
    working_tree: bool | None = None,
) -> dict[str, Any]:
    """Collect read-only git branch, HEAD, and diff statistics (supporting working-tree mode)."""
    head = _run_tokens(["git", "rev-parse", "--short", "HEAD"], repo_root)
    branch = _run_tokens(["git", "rev-parse", "--abbrev-ref", "HEAD"], repo_root)
    status = _run_tokens(["git", "status", "--short"], repo_root)
    dirty_entries = [line for line in status["stdout"].splitlines() if line.strip()]
    use_wt = working_tree if working_tree is not None else bool(dirty_entries and base_ref == "HEAD~1")

    if use_wt:
        diff_stat = _run_tokens(["git", "diff", "--stat", "HEAD"], repo_root)
        changed_files_res = _run_tokens(["git", "diff", "--name-only", "HEAD"], repo_root)
        untracked = [line[3:].strip() for line in dirty_entries if line.startswith("?? ")]
    else:
        diff_stat = _run_tokens(["git", "diff", "--stat", f"{base_ref}..HEAD"], repo_root)
        if not diff_stat["ok"]:
            diff_stat = _run_tokens(["git", "diff", "--stat", "HEAD"], repo_root)
        changed_files_res = _run_tokens(["git", "diff", "--name-only", f"{base_ref}..HEAD"], repo_root)
        if not changed_files_res["ok"]:
            changed_files_res = _run_tokens(["git", "diff", "--name-only", "HEAD"], repo_root)
        untracked = []

    changed_files = [line.strip() for line in changed_files_res["stdout"].splitlines() if line.strip()]
    for u in untracked:
        if u and u not in changed_files:
            changed_files.append(u)

    return {
        "head_sha": head["stdout"] or "unknown",
        "branch": branch["stdout"] or "unknown",
        "diff_mode": "working-tree" if use_wt else f"range:{base_ref}..HEAD",
        "dirty_entries": dirty_entries,
        "diff_stat": diff_stat["stdout"],
        "changed_files": changed_files,
    }


def _split_command(raw_cmd: str) -> list[str]:
    """Tokenize a command string safely across POSIX and Windows paths."""
    tokens = shlex.split(raw_cmd, posix=(sys.platform != "win32"))
    if sys.platform != "win32":
        return tokens
    cleaned: list[str] = []
    for tok in tokens:
        if len(tok) >= 2 and ((tok[0] == '"' and tok[-1] == '"') or (tok[0] == "'" and tok[-1] == "'")):
            cleaned.append(tok[1:-1])
        else:
            cleaned.append(tok)
    return cleaned


def run_verification_checks(repo_root: Path, check_commands: list[str]) -> list[dict[str, Any]]:
    """Run tokenized verification commands and record grounded exit codes."""
    results: list[dict[str, Any]] = []
    for raw_cmd in check_commands:
        tokens = _split_command(raw_cmd)
        if not tokens:
            continue
        res = _run_tokens(tokens, repo_root, timeout=120)
        digest = hashlib.sha256(f"{res['command']}\n{res['stdout']}\n{res['stderr']}".encode("utf-8")).hexdigest()[:16]
        res["evidence_sha256"] = digest
        results.append(res)
    return results


def build_pr_evidence(
    repo_root: Path,
    base_ref: str = "HEAD~1",
    check_commands: list[str] | None = None,
    working_tree: bool | None = None,
) -> dict[str, Any]:
    """Build a verifiable PR evidence payload anchored to git and check output."""
    git_info = collect_git_evidence(repo_root, base_ref=base_ref, working_tree=working_tree)
    checks = run_verification_checks(repo_root, check_commands or [])
    all_passed = all(c["ok"] for c in checks) if checks else True
    payload = {
        "schema": "agent-skills.pr-evidence.v1",
        "generated_at": dt.datetime.now(dt.timezone.utc).isoformat().replace("+00:00", "Z"),
        "git": git_info,
        "checks": checks,
        "summary": {
            "total_checks": len(checks),
            "passed_checks": sum(1 for c in checks if c["ok"]),
            "failed_checks": sum(1 for c in checks if not c["ok"]),
            "all_passed": all_passed,
        },
    }
    canonical = json.dumps(payload, sort_keys=True, ensure_ascii=False)
    payload["bundle_sha256"] = hashlib.sha256(canonical.encode("utf-8")).hexdigest()
    return payload


def render_markdown(payload: dict[str, Any]) -> str:
    """Format a grounded PR evidence bundle as reviewer-ready Markdown."""
    git_info = payload["git"]
    summary = payload["summary"]
    lines = [
        "## PR Verification Evidence Bundle",
        "",
        f"- **Branch:** `{git_info['branch']}` (`{git_info['head_sha']}`)",
        f"- **Changed Files:** {len(git_info['changed_files'])}",
        f"- **Checks:** {summary['passed_checks']} / {summary['total_checks']} passed (`all_passed={summary['all_passed']}`)",
        f"- **Bundle SHA-256:** `{payload['bundle_sha256'][:16]}`",
        "",
        "| Command | Result | Exit | Evidence Hash |",
        "| --- | --- | ---: | --- |",
    ]
    for item in payload["checks"]:
        badge = "PASS" if item["ok"] else "FAIL"
        lines.append(f"| `{item['command']}` | {badge} | {item['exit_code']} | `{item['evidence_sha256']}` |")
    if not payload["checks"]:
        lines.append("| *(no checks requested)* | SKIP | 0 | `n/a` |")
    return "\n".join(lines) + "\n"


def run_self_test() -> int:
    """Run offline self-test exercising tokenized verification and bundle hashing."""
    import tempfile

    with tempfile.TemporaryDirectory() as tmp:
        tmp_path = Path(tmp)
        sample_cmd = f"{sys.executable} -c \"print('evidence-ok')\""
        bundle = build_pr_evidence(ROOT, base_ref="HEAD", check_commands=[sample_cmd])
        assert bundle["schema"] == "agent-skills.pr-evidence.v1"
        assert bundle["summary"]["total_checks"] == 1
        assert bundle["summary"]["passed_checks"] == 1
        assert bundle["summary"]["all_passed"] is True
        md = render_markdown(bundle)
        assert "PR Verification Evidence Bundle" in md
        out_file = tmp_path / "pr-evidence.json"
        out_file.write_text(json.dumps(bundle, indent=2), encoding="utf-8")
        assert json.loads(out_file.read_text(encoding="utf-8"))["bundle_sha256"] == bundle["bundle_sha256"]

    print("PASS: build-pr-evidence.py self-test")
    return 0


def main() -> int:
    parser = argparse.ArgumentParser(description="Build grounded PR verification evidence bundle.")
    parser.add_argument("--base", default="HEAD~1", help="Base git ref for diff summary.")
    parser.add_argument(
        "--working-tree",
        action="store_true",
        help="Capture uncommitted working-tree and untracked diff against HEAD.",
    )
    parser.add_argument("--check", action="append", default=[], help="Verification command to execute.")
    parser.add_argument("--out", help="Optional output file path (.json or .md).")
    parser.add_argument("--json", action="store_true", help="Emit JSON output instead of Markdown.")
    parser.add_argument("--self-test", action="store_true", help="Run built-in self-test and exit.")
    args = parser.parse_args()

    if args.self_test:
        return run_self_test()

    payload = build_pr_evidence(
        ROOT,
        base_ref=args.base,
        check_commands=args.check,
        working_tree=True if args.working_tree else None,
    )
    text = json.dumps(payload, indent=2) if args.json else render_markdown(payload)
    if args.out:
        out_path = Path(args.out)
        out_path.parent.mkdir(parents=True, exist_ok=True)
        out_path.write_text(text, encoding="utf-8")
    print(text)
    return 0 if payload["summary"]["all_passed"] else 1


if __name__ == "__main__":
    sys.exit(main())
