#!/usr/bin/env python3
"""Deterministic Stop / Finish Gate verifying post-edit test evidence and TaskContract scope."""

from __future__ import annotations

import argparse
import importlib.util
import json
import os
import re
import shlex
import subprocess
import sys
import tempfile
import time
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any

if sys.platform == "win32":
    for _stream in (sys.stdout, sys.stderr):
        if hasattr(_stream, "reconfigure"):
            try:
                _stream.reconfigure(encoding="utf-8", errors="replace")
            except Exception:
                pass


VERIFY_CMD_RE = re.compile(
    r"\b(pytest|unittest|validate-all\.py|validate-policies(?:\.py)?|npm\s+test|node\s+--test|"
    r"go\s+test|go\s+build|cargo\s+test|cargo\s+check|vitest|jest|hugo|eslint|ruff|mypy|black|flake8|tsc)\b",
    re.IGNORECASE,
)

DELETE_CMD_RE = re.compile(
    r"\b(git\s+(?:rm|mv)|rm|unlink|del|remove-item)\b",
    re.IGNORECASE,
)

_DELETE_VERBS = {"rm", "unlink", "del", "erase", "remove-item", "ri"}
_GIT_DELETE_SUBCMDS = {"rm", "mv"}
_SHELL_RUNNERS = {"sh", "bash", "zsh", "dash", "ksh"}

EDIT_TOOLS_AND_OPS = {
    "write",
    "edit",
    "multiedit",
    "write_file",
    "edit_file",
    "create_file",
    "delete_file",
    "move_file",
    "replace_file_content",
    "multi_replace_file_content",
    "write_to_file",
    "afterfileedit",
}

HARNESS_ARTIFACT_PREFIXES = (
    ".agent/audit/",
    "core/observability/spans/",
)

_TASK_CONTRACT_MOD: Any = None


def pack_root() -> Path:
    env = os.environ.get("AGENT_SKILLS_ROOT", "").strip()
    if env:
        return Path(env)
    return Path(__file__).resolve().parents[3]


def _load_task_contract_mod() -> Any:
    global _TASK_CONTRACT_MOD
    if _TASK_CONTRACT_MOD is not None:
        return _TASK_CONTRACT_MOD
    tc_path = Path(__file__).resolve().parents[1] / "task-contract.py"
    if not tc_path.is_file():
        tc_path = pack_root() / "core" / "scripts" / "task-contract.py"
    spec = importlib.util.spec_from_file_location("task_contract_mod", str(tc_path))
    if spec is None or spec.loader is None:
        raise RuntimeError(f"Cannot load task-contract helper from {tc_path}")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    _TASK_CONTRACT_MOD = mod
    return mod


def get_disabled_hooks() -> set[str]:
    raw = os.environ.get("AGENT_DISABLED_HOOKS", "")
    return {item.strip().lower().replace("_", "-") for item in raw.split(",") if item.strip()}


def parse_iso_ts(raw: str | None) -> float | None:
    if not raw or not isinstance(raw, str):
        return None
    try:
        dt = datetime.fromisoformat(raw.strip().replace("Z", "+00:00"))
        if dt.tzinfo is None:
            dt = dt.replace(tzinfo=timezone.utc)
        return dt.timestamp()
    except ValueError:
        return None


def _read_stdin_payload() -> dict[str, Any]:
    if sys.stdin is None or sys.stdin.isatty():
        return {}
    try:
        fd = sys.stdin.fileno()
        if sys.platform == "win32":
            import ctypes
            from ctypes import wintypes
            import msvcrt

            handle = msvcrt.get_osfhandle(fd)
            kernel32 = ctypes.windll.kernel32
            ftype = kernel32.GetFileType(handle)
            if ftype == 1:  # FILE_TYPE_DISK
                raw = sys.stdin.read().strip()
            elif ftype == 3:  # FILE_TYPE_PIPE
                avail = wintypes.DWORD(0)
                ok = kernel32.PeekNamedPipe(handle, None, 0, None, ctypes.byref(avail), None)
                if ok and avail.value == 0:
                    time.sleep(0.01)
                    ok = kernel32.PeekNamedPipe(handle, None, 0, None, ctypes.byref(avail), None)
                if not ok or avail.value == 0:
                    return {}
                raw = os.read(fd, min(avail.value, 1_048_576)).decode("utf-8", errors="replace").strip()
            else:
                return {}
        else:
            import select

            ready, _, _ = select.select([fd], [], [], 0.01)
            if not ready:
                return {}
            raw = os.read(fd, 1_048_576).decode("utf-8", errors="replace").strip()
        if not raw:
            return {}
        data = json.loads(raw)
        return data if isinstance(data, dict) else {}
    except Exception:
        return {}


def resolve_spans_file(
    *,
    spans_file_arg: Path | None,
    trace_id_arg: str,
    contract: dict[str, Any] | None,
    repo_root: Path,
    stdin_data: dict[str, Any] | None = None,
) -> tuple[Path | None, str]:
    if spans_file_arg is not None:
        return spans_file_arg, trace_id_arg.strip()

    raw_trace = (
        trace_id_arg.strip()
        or os.environ.get("AGENT_TRACE_ID", "").strip()
        or str((stdin_data or {}).get("trace_id") or "").strip()
        or (str(contract.get("trace_id") or "").strip() if contract else "")
    )
    if not raw_trace:
        return None, ""

    norm_trace = raw_trace.replace("-", "")[:32].ljust(32, "0")
    for env_key in ("AGENT_SPANS_DIR", "AGENT_TRACE_SPANS_DIR"):
        env_dir = os.environ.get(env_key, "").strip()
        if env_dir:
            return Path(env_dir) / f"{norm_trace}.jsonl", norm_trace

    repo_cand = repo_root / "core" / "observability" / "spans" / f"{norm_trace}.jsonl"
    if repo_cand.is_file():
        return repo_cand, norm_trace
    return pack_root() / "core" / "observability" / "spans" / f"{norm_trace}.jsonl", norm_trace


def _load_spans(span_file: Path | None) -> list[tuple[int, dict[str, Any]]]:
    if span_file is None or not span_file.is_file():
        return []
    spans: list[tuple[int, dict[str, Any]]] = []
    for idx, line in enumerate(span_file.read_text(encoding="utf-8", errors="replace").splitlines(), start=1):
        stripped = line.strip()
        if not stripped:
            continue
        try:
            obj = json.loads(stripped)
            if isinstance(obj, dict):
                spans.append((idx, obj))
        except json.JSONDecodeError:
            continue
    return spans


def _collect_git_changes(repo_root: Path, tc_mod: Any) -> tuple[bool, list[str], set[str]]:
    env = os.environ.copy()
    env["GIT_OPTIONAL_LOCKS"] = "0"
    changed: set[str] = set()
    untracked: set[str] = set()

    st = subprocess.run(
        ["git", "-c", "core.quotePath=false", "-C", str(repo_root), "status", "--porcelain", "-uall"],
        env=env,
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        check=False,
        timeout=10,
    )
    if st.returncode != 0:
        return False, [], set()

    # Preserve leading spaces on porcelain status lines (e.g. " M path").
    for line in st.stdout.splitlines():
        if len(line) < 4:
            continue
        xy = line[:2]
        raw_path = line[3:]
        if " -> " in raw_path and ("R" in xy or "C" in xy):
            old_p, new_p = raw_path.split(" -> ", 1)
            candidate_paths = [old_p, new_p]
        else:
            candidate_paths = [raw_path]

        for cand in candidate_paths:
            if cand.startswith('"') and cand.endswith('"') and len(cand) >= 2:
                cand = cand[1:-1]
            norm, err = tc_mod.normalize_rel_path(cand, repo_root=repo_root)
            if not err and norm and norm != ".":
                changed.add(norm)
                if xy == "??":
                    untracked.add(norm)

    diff = subprocess.run(
        ["git", "-c", "core.quotePath=false", "-C", str(repo_root), "diff", "--name-only", "HEAD"],
        env=env,
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        check=False,
        timeout=10,
    )
    if diff.returncode == 0:
        for line in diff.stdout.splitlines():
            raw_path = line.strip()
            if not raw_path:
                continue
            norm, err = tc_mod.normalize_rel_path(raw_path, repo_root=repo_root)
            if not err and norm and norm != ".":
                changed.add(norm)

    return True, sorted(changed), untracked


def _is_harness_artifact(
    rel_path: str,
    contract_rel: str | None,
    span_file_rel: str | None,
    untracked: set[str],
) -> bool:
    if any(rel_path.startswith(pref) for pref in HARNESS_ARTIFACT_PREFIXES):
        return True
    if rel_path in untracked and rel_path in {contract_rel, span_file_rel}:
        return True
    return False


def _extract_cmd(span: dict[str, Any]) -> str:
    attrs = span.get("attributes") if isinstance(span.get("attributes"), dict) else {}
    return str(
        attrs.get("command")
        or attrs.get("tool.command")
        or attrs.get("tool.summary")
        or span.get("command")
        or ""
    ).strip()


def _extract_exit_code(span: dict[str, Any]) -> int | None:
    attrs = span.get("attributes") if isinstance(span.get("attributes"), dict) else {}
    val = attrs.get("exit_code")
    if val is None:
        val = span.get("exit_code")
    if val is None or val == "":
        return None
    try:
        return int(val)
    except (TypeError, ValueError):
        return None


def _is_span_pass(span: dict[str, Any]) -> bool:
    status = str(span.get("status", "")).strip().lower()
    exit_code = _extract_exit_code(span)
    return status == "ok" and (exit_code is None or exit_code == 0)


def _is_span_fail(span: dict[str, Any]) -> bool:
    status = str(span.get("status", "")).strip().lower()
    exit_code = _extract_exit_code(span)
    return status == "error" or (exit_code is not None and exit_code != 0)


def _span_order_key(idx: int, span: dict[str, Any], last_seen_ts: float = 0.0) -> tuple[float, int]:
    ts = parse_iso_ts(span.get("end_time") or span.get("start_time") or span.get("timestamp"))
    effective_ts = ts if ts is not None else last_seen_ts
    return (effective_ts, idx)


def _cmd_matches_pattern(command: str, pattern: str) -> bool:
    if not command or not pattern:
        return False
    if pattern.lower() in command.lower():
        return True
    try:
        return bool(re.search(pattern, command, re.IGNORECASE))
    except re.error:
        return False


def _strip_token_quotes(tok: str) -> str:
    s = tok.strip()
    while len(s) >= 2 and s[0] == s[-1] and s[0] in {"'", '"'}:
        s = s[1:-1]
    return s.strip("'\"")


def _tokenize_cmd_segments(cmd: str) -> list[list[str]]:
    segments: list[list[str]] = []
    try:
        lex = shlex.shlex(cmd, posix=False, punctuation_chars=";|&")
        lex.whitespace_split = True
        cur: list[str] = []
        for tok in lex:
            if tok and set(tok) <= {";", "|", "&"}:
                if cur:
                    segments.append(cur)
                    cur = []
            else:
                cur.append(tok)
        if cur:
            segments.append(cur)
        return segments
    except ValueError:
        for raw_seg in re.split(r"(?:&&|\|\||;|\|)", cmd):
            stripped = raw_seg.strip()
            if not stripped:
                continue
            try:
                seg_toks = shlex.split(stripped, posix=False)
            except ValueError:
                seg_toks = stripped.split()
            if seg_toks:
                segments.append(seg_toks)
        return segments


def _extract_segment_delete_targets(seg_tokens: list[str], _depth: int = 0) -> list[str]:
    if not seg_tokens or _depth > 4:
        return []
    idx = 0
    n = len(seg_tokens)

    while idx < n:
        clean = _strip_token_quotes(seg_tokens[idx])
        if not clean:
            idx += 1
            continue
        if re.match(r"^[A-Za-z_][A-Za-z0-9_]*=.*", clean):
            idx += 1
            continue
        verb = Path(clean.replace("\\", "/")).name.lower()
        base_verb = verb[:-4] if verb.endswith(".exe") else verb

        if base_verb in {"sudo", "env", "command", "nohup"}:
            idx += 1
            while idx < n:
                opt = _strip_token_quotes(seg_tokens[idx])
                if opt == "--":
                    idx += 1
                    break
                if opt.startswith("-"):
                    idx += 1
                    if base_verb in {"sudo", "env"} and opt in {"-u", "-g", "-C"} and idx < n:
                        idx += 1
                    continue
                break
            continue

        if base_verb == "timeout":
            idx += 1
            while idx < n and _strip_token_quotes(seg_tokens[idx]).startswith("-"):
                idx += 1
            if idx < n and re.fullmatch(r"\d+(?:\.\d+)?[smhd]?", _strip_token_quotes(seg_tokens[idx]), re.IGNORECASE):
                idx += 1
            continue

        if base_verb == "cmd":
            idx += 1
            while idx < n:
                opt = _strip_token_quotes(seg_tokens[idx]).lower()
                if opt in {"/c", "/k"}:
                    idx += 1
                    if idx < n and len(seg_tokens[idx:]) == 1:
                        return _extract_delete_cmd_targets(_strip_token_quotes(seg_tokens[idx]), _depth + 1)
                    break
                if opt.startswith("/") or opt.startswith("-"):
                    idx += 1
                    continue
                break
            continue

        if base_verb in {"powershell", "pwsh"}:
            idx += 1
            while idx < n:
                opt = _strip_token_quotes(seg_tokens[idx]).lower()
                if opt in {"-c", "-command", "/c", "/command"}:
                    idx += 1
                    if idx < n:
                        joined = " ".join(_strip_token_quotes(t) for t in seg_tokens[idx:])
                        return _extract_delete_cmd_targets(joined, _depth + 1)
                    return []
                if opt in {"-executionpolicy", "-ep", "-windowstyle", "-w"}:
                    idx += 2
                    continue
                if opt.startswith("-") or opt.startswith("/"):
                    idx += 1
                    continue
                break
            continue

        if base_verb in _SHELL_RUNNERS:
            idx += 1
            while idx < n:
                opt = _strip_token_quotes(seg_tokens[idx])
                if opt.startswith("-") and "c" in opt.lstrip("-"):
                    idx += 1
                    if idx < n:
                        return _extract_delete_cmd_targets(_strip_token_quotes(seg_tokens[idx]), _depth + 1)
                    return []
                if opt.startswith("-"):
                    idx += 1
                    continue
                break
            continue

        break

    if idx >= n:
        return []

    cmd_tok = Path(_strip_token_quotes(seg_tokens[idx]).replace("\\", "/")).name.lower()
    if cmd_tok.endswith(".exe"):
        cmd_tok = cmd_tok[:-4]
    idx += 1

    is_git_delete = False
    if cmd_tok == "git":
        subcmd = ""
        while idx < n:
            gtok = _strip_token_quotes(seg_tokens[idx])
            if not gtok:
                idx += 1
                continue
            if gtok.startswith("-"):
                idx += 1
                if gtok in {"-C", "-c", "--git-dir", "--work-tree", "--namespace"} and idx < n:
                    idx += 1
                continue
            subcmd = gtok.lower()
            idx += 1
            break
        if subcmd not in _GIT_DELETE_SUBCMDS:
            return []
        is_git_delete = True
    elif cmd_tok not in _DELETE_VERBS:
        return []

    targets: list[str] = []
    end_of_opts = False
    for raw_tok in seg_tokens[idx:]:
        tok = _strip_token_quotes(raw_tok)
        if not tok:
            continue
        if tok == "--" and not end_of_opts:
            end_of_opts = True
            continue
        if not end_of_opts:
            if tok.startswith("-"):
                opt_name, opt_sep, opt_val = tok.lower().partition(":")
                if (opt_name in {"--dry-run", "--whatif"} and not opt_sep) or (
                    opt_name in {"-wi", "-wh", "-wha", "-what", "-whati", "-whatif"}
                    and (not opt_sep or opt_val in {"1", "true", "$true"})
                ):
                    return []
                if is_git_delete and not tok.startswith("--") and "=" not in tok and "n" in tok[1:]:
                    return []
                if "=" in tok:
                    k, v = tok.split("=", 1)
                    if k.lower() in {"-path", "--path", "-literalpath", "--literalpath"}:
                        tok = _strip_token_quotes(v)
                    else:
                        continue
                else:
                    continue
            elif re.fullmatch(r"/[a-zA-Z](?::.*)?", tok):
                continue

        norm = tok.replace("\\", "/")
        while norm.startswith("./"):
            norm = norm[2:]
        norm = re.sub(r"/+", "/", norm)
        if not norm or norm in {".", ".."}:
            continue
        targets.append(norm)
    return targets


def _extract_delete_cmd_targets(cmd: str, _depth: int = 0) -> list[str]:
    if not cmd or _depth > 4 or not DELETE_CMD_RE.search(cmd):
        return []
    targets: list[str] = []
    for seg_tokens in _tokenize_cmd_segments(cmd):
        if not DELETE_CMD_RE.search(" ".join(seg_tokens)):
            continue
        targets.extend(_extract_segment_delete_targets(seg_tokens, _depth))
    return targets


def _cmd_deletes_path(ev_cmd: str, rel_p: str) -> bool:
    rel_name = Path(rel_p).name
    for target in _extract_delete_cmd_targets(ev_cmd):
        if target == rel_p:
            return True
        if "/" not in target and target == rel_name:
            return True
    return False


def evaluate_finish_gate(
    *,
    contract_arg: Path | None = None,
    trace_id_arg: str = "",
    spans_file_arg: Path | None = None,
    repo_root: Path | None = None,
    strict: bool = False,
    stdin_data: dict[str, Any] | None = None,
) -> tuple[int, dict[str, Any]]:
    disabled = get_disabled_hooks()
    if "finish-gate" in disabled or "all" in disabled:
        return 0, {
            "passed": True,
            "mode": "disabled",
            "skipped": True,
            "reason": "disabled via AGENT_DISABLED_HOOKS",
            "violations": [],
        }

    tc_mod = _load_task_contract_mod()
    root = tc_mod._resolve_clean_path(repo_root or Path.cwd())

    explicit_contract = (contract_arg is not None and str(contract_arg).strip() != "") or bool(
        os.environ.get("AGENT_TASK_CONTRACT_PATH", "").strip()
    )
    contract_path = tc_mod.resolve_contract_path(contract_arg, root)
    contract: dict[str, Any] | None = None

    if explicit_contract or contract_path.is_file():
        try:
            contract = tc_mod.load_contract(contract_path, validate=True)
        except Exception as exc:
            return 1, {
                "passed": False,
                "mode": "contract_error",
                "contract_path": str(contract_path),
                "violations": [{"type": "contract_error", "message": str(exc)}],
                "reason": f"TaskContract load/validation failed: {exc}",
            }

    span_file, norm_trace = resolve_spans_file(
        spans_file_arg=spans_file_arg,
        trace_id_arg=trace_id_arg,
        contract=contract,
        repo_root=root,
        stdin_data=stdin_data,
    )
    spans = _load_spans(span_file)

    if contract is None and not spans:
        if strict:
            return 1, {
                "passed": False,
                "mode": "strict_no_evidence",
                "violations": [{"type": "missing_evidence", "message": "Strict finish-gate requires TaskContract or trace spans"}],
                "reason": "No active TaskContract or trace spans in --strict mode",
            }
        return 0, {
            "passed": True,
            "mode": "pass-through",
            "violations": [],
            "reason": "No active TaskContract or trace spans",
        }

    git_available, git_changed, untracked = _collect_git_changes(root, tc_mod)
    contract_rel: str | None = None
    try:
        contract_rel = tc_mod._resolve_clean_path(contract_path).relative_to(root).as_posix()
    except ValueError:
        contract_rel = None

    span_file_rel: str | None = None
    if span_file is not None:
        try:
            span_file_rel = tc_mod._resolve_clean_path(span_file).relative_to(root).as_posix()
        except ValueError:
            span_file_rel = None

    edit_span_files: set[str] = set()
    edit_events: list[tuple[tuple[float, int], float | None, int]] = []
    delete_events: list[tuple[tuple[float, int], str]] = []
    delete_cmd_events: list[tuple[tuple[float, int], str]] = []
    verify_candidates: list[tuple[tuple[float, int], float | None, int, str, dict[str, Any]]] = []

    last_seen_ts = 0.0
    for idx, span in spans:
        attrs = span.get("attributes") if isinstance(span.get("attributes"), dict) else {}
        hook = str(attrs.get("hook") or "").strip().lower()
        tool = str(attrs.get("tool_name") or span.get("operation") or "").strip().lower()
        ts = parse_iso_ts(span.get("end_time") or span.get("start_time") or span.get("timestamp"))
        if ts is not None:
            last_seen_ts = max(last_seen_ts, ts)
        order_key = _span_order_key(idx, span, last_seen_ts)

        if hook == "afterfileedit" or tool in EDIT_TOOLS_AND_OPS:
            edit_events.append((order_key, ts, idx))
            fp = str(attrs.get("file_path") or "").strip()
            if fp:
                norm_fp, err = tc_mod.normalize_rel_path(fp, repo_root=root)
                if not err and norm_fp and norm_fp != ".":
                    edit_span_files.add(norm_fp)
                    if tool in {"delete_file", "move_file"} and not _is_span_fail(span):
                        delete_events.append((order_key, norm_fp))
            if tool == "move_file" and not _is_span_fail(span):
                src_fp = str(attrs.get("old_path") or attrs.get("source") or "").strip()
                if src_fp:
                    norm_src, err_src = tc_mod.normalize_rel_path(src_fp, repo_root=root)
                    if not err_src and norm_src and norm_src != ".":
                        delete_events.append((order_key, norm_src))

        cmd = _extract_cmd(span)
        if cmd:
            verify_candidates.append((order_key, ts, idx, cmd, span))
            if not _is_span_fail(span) and DELETE_CMD_RE.search(cmd):
                delete_cmd_events.append((order_key, cmd))

    all_changed = sorted(set(git_changed) | (edit_span_files if not git_available else set()))
    code_changed = [p for p in all_changed if not _is_harness_artifact(p, contract_rel, span_file_rel, untracked)]

    violations: list[dict[str, Any]] = []

    if contract is not None:
        forbidden_pats = contract.get("forbidden_paths") or []
        for path in all_changed:
            for pat in forbidden_pats:
                if isinstance(pat, str) and tc_mod.match_glob_or_prefix(path, pat):
                    violations.append({
                        "type": "forbidden_path",
                        "path": path,
                        "pattern": pat,
                        "message": f"Modified path '{path}' matches forbidden pattern '{pat}'",
                    })
                    break

        owns_pats = contract.get("owns") or []
        if owns_pats:
            for path in code_changed:
                if not any(isinstance(pat, str) and tc_mod.match_glob_or_prefix(path, pat) for pat in owns_pats):
                    violations.append({
                        "type": "out_of_scope",
                        "path": path,
                        "owns": owns_pats,
                        "message": f"Modified path '{path}' is outside TaskContract owns: {owns_pats}",
                    })

    max_dirty_mtime: float | None = None
    for rel_p in code_changed:
        disk_p = root / rel_p
        if disk_p.is_file():
            try:
                mt = disk_p.stat().st_mtime
                if max_dirty_mtime is None or mt > max_dirty_mtime:
                    max_dirty_mtime = mt
            except OSError:
                pass

    last_edit_key: tuple[float, int] | None = max((ev[0] for ev in edit_events), default=None)
    last_edit_ts: float | None = max((ev[1] for ev in edit_events if ev[1] is not None), default=None)
    span_file_mtime: float | None = None
    if span_file is not None and span_file.is_file():
        try:
            span_file_mtime = span_file.stat().st_mtime
        except OSError:
            span_file_mtime = None

    has_edits = bool(code_changed) or bool(edit_events)
    max_span_idx = max((idx for idx, _ in spans), default=0)
    deleted_changed = [p for p in code_changed if not (root / p).is_file() and not (root / p).is_dir()]

    def _is_mtime_stale(pass_ts: float | None, pass_idx: int) -> bool:
        if max_dirty_mtime is None:
            return False
        if pass_ts is not None and pass_ts > 0:
            return max_dirty_mtime > pass_ts
        if span_file_mtime is not None:
            if pass_idx < max_span_idx:
                return True
            return max_dirty_mtime > span_file_mtime
        return True

    def _has_unverified_deletion(pass_key: tuple[float, int]) -> bool:
        for rel_p in deleted_changed:
            has_prior_del = any(
                ev_key < pass_key and ev_path == rel_p for ev_key, ev_path in delete_events
            ) or any(
                ev_key < pass_key and _cmd_deletes_path(ev_cmd, rel_p)
                for ev_key, ev_cmd in delete_cmd_events
            )
            if not has_prior_del:
                return True
        return False

    raw_required_checks = contract.get("required_checks") if contract else None
    active_required_checks: list[tuple[str, str]] = []
    if raw_required_checks:
        for item in raw_required_checks:
            if isinstance(item, str):
                active_required_checks.append((item, item))
            elif item.get("required", True):
                active_required_checks.append((item["name"], item["command_pattern"]))

    if active_required_checks:
        for check_name, pat in active_required_checks:

            matching = [c for c in verify_candidates if _cmd_matches_pattern(c[3], pat)]
            passing = [c for c in matching if _is_span_pass(c[4])]
            failing = [c for c in matching if _is_span_fail(c[4])]

            if not passing:
                if failing:
                    violations.append({
                        "type": "failed_check",
                        "check": check_name,
                        "pattern": pat,
                        "message": f"Required check '{check_name}' failed and has no passing run",
                    })
                else:
                    violations.append({
                        "type": "missing_evidence",
                        "check": check_name,
                        "pattern": pat,
                        "message": f"No passing trace span found for required check '{check_name}' ({pat})",
                    })
                continue

            best_pass = max(passing, key=lambda c: c[0])
            if failing:
                last_fail = max(failing, key=lambda c: c[0])
                if last_fail[0] > best_pass[0]:
                    violations.append({
                        "type": "failed_check",
                        "check": check_name,
                        "pattern": pat,
                        "message": f"Required check '{check_name}' has a failing run after its last pass",
                    })
                    continue

            if last_edit_key is not None and not (best_pass[0] > last_edit_key):
                violations.append({
                    "type": "stale_evidence",
                    "check": check_name,
                    "pattern": pat,
                    "message": f"Passing run for '{check_name}' predates the last file edit",
                })
                continue

            if _is_mtime_stale(best_pass[1], best_pass[2]) or _has_unverified_deletion(best_pass[0]):
                violations.append({
                    "type": "stale_evidence",
                    "check": check_name,
                    "pattern": pat,
                    "message": f"Modified or deleted file on disk is newer than the last passing '{check_name}' span",
                })
    elif has_edits:
        matching = [c for c in verify_candidates if VERIFY_CMD_RE.search(c[3])]
        passing = [c for c in matching if _is_span_pass(c[4])]
        failing = [c for c in matching if _is_span_fail(c[4])]

        if not passing:
            if failing:
                violations.append({
                    "type": "failed_check",
                    "message": "Verification command failed after edits with no subsequent passing run",
                })
            else:
                violations.append({
                    "type": "missing_evidence",
                    "message": "Code edits detected without a passing test/lint/validator verification span",
                })
        else:
            best_pass = max(passing, key=lambda c: c[0])
            already_flagged = False
            if failing and max(failing, key=lambda c: c[0])[0] > best_pass[0]:
                violations.append({
                    "type": "failed_check",
                    "message": "A verification command failed after the last passing verification span",
                })
                already_flagged = True
            elif last_edit_key is not None and not (best_pass[0] > last_edit_key):
                violations.append({
                    "type": "stale_evidence",
                    "message": "Last passing verification span predates the latest file edit",
                })
                already_flagged = True

            if not already_flagged and (_is_mtime_stale(best_pass[1], best_pass[2]) or _has_unverified_deletion(best_pass[0])):
                violations.append({
                    "type": "stale_evidence",
                    "message": "Modified or deleted file on disk is newer than the last passing verification span",
                })

    passed = len(violations) == 0
    payload: dict[str, Any] = {
        "passed": passed,
        "mode": "enforced",
        "trace_id": norm_trace,
        "spans_file": str(span_file) if span_file else "",
        "contract_path": str(contract_path) if contract else "",
        "changed_files": code_changed,
        "violations": violations,
        "reason": (
            "All finish-gate scope and verification checks passed"
            if passed
            else "; ".join(v["message"] for v in violations)
        ),
    }
    return (0 if passed else 1), payload


def run_self_test() -> int:
    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp)
        subprocess.run(["git", "init"], cwd=str(root), capture_output=True, check=True)
        subprocess.run(["git", "config", "user.email", "test@example.com"], cwd=str(root), capture_output=True, check=True)
        subprocess.run(["git", "config", "user.name", "Test User"], cwd=str(root), capture_output=True, check=True)

        (root / "src").mkdir()
        (root / "src" / "app.py").write_text("x = 1\n", encoding="utf-8")
        (root / "README.md").write_text("# readme\n", encoding="utf-8")
        subprocess.run(["git", "add", "."], cwd=str(root), capture_output=True, check=True)
        subprocess.run(["git", "commit", "-m", "init"], cwd=str(root), capture_output=True, check=True)

        # 1. Pass-through when no contract and no trace spans exist
        rc, res = evaluate_finish_gate(repo_root=root)
        assert rc == 0 and res["mode"] == "pass-through"

        # 2. Strict mode fails without contract/spans
        rc_s, _ = evaluate_finish_gate(repo_root=root, strict=True)
        assert rc_s == 1

        contract_path = root / "contract.json"
        contract_data = {
            "schema_version": "1.0",
            "task_id": "fg-selftest",
            "goal": "Test finish gate",
            "owns": ["src/**"],
            "forbidden_paths": ["src/secrets/**"],
            "required_checks": [{"name": "pytest", "command_pattern": "pytest", "required": True}],
            "acceptance_criteria": ["pytest passes"],
            "budgets": {"max_tool_calls": 50},
            "trace_id": "a" * 32,
        }
        contract_path.write_text(json.dumps(contract_data), encoding="utf-8")
        spans_file = root / "spans.jsonl"

        (root / "src" / "app.py").write_text("x = 2\n", encoding="utf-8")
        now_utc = datetime.now(timezone.utc)
        t_early = (now_utc - timedelta(seconds=120)).isoformat().replace("+00:00", "Z")
        t_edit = (now_utc - timedelta(seconds=30)).isoformat().replace("+00:00", "Z")
        t_pass = (now_utc + timedelta(seconds=5)).isoformat().replace("+00:00", "Z")

        # 3. Missing verification evidence -> fail
        spans_file.write_text(
            json.dumps({
                "trace_id": "a" * 32,
                "span_id": "1" * 16,
                "role": "backend-developer",
                "operation": "edit_file",
                "start_time": t_edit,
                "end_time": t_edit,
                "status": "ok",
                "attributes": {"hook": "afterFileEdit", "tool_name": "edit_file", "file_path": "src/app.py"},
            }) + "\n",
            encoding="utf-8",
        )
        rc, res = evaluate_finish_gate(contract_arg=contract_path, spans_file_arg=spans_file, repo_root=root)
        assert rc == 1 and res["violations"][0]["type"] == "missing_evidence"

        # 4. Stale evidence (verify before edit) -> fail
        spans_file.write_text(
            json.dumps({
                "trace_id": "a" * 32,
                "span_id": "1" * 16,
                "role": "backend-developer",
                "operation": "run_terminal_cmd",
                "start_time": t_early,
                "end_time": t_early,
                "status": "ok",
                "attributes": {"hook": "postToolUse", "command": "pytest -q", "exit_code": 0},
            }) + "\n" + spans_file.read_text(encoding="utf-8"),
            encoding="utf-8",
        )
        rc, res = evaluate_finish_gate(contract_arg=contract_path, spans_file_arg=spans_file, repo_root=root)
        assert rc == 1 and res["violations"][0]["type"] == "stale_evidence"

        # 5. Fresh verify after edit -> pass
        with spans_file.open("a", encoding="utf-8") as fh:
            fh.write(json.dumps({
                "trace_id": "a" * 32,
                "span_id": "2" * 16,
                "role": "backend-developer",
                "operation": "run_terminal_cmd",
                "start_time": t_pass,
                "end_time": t_pass,
                "status": "ok",
                "attributes": {"hook": "postToolUse", "command": "pytest -q", "exit_code": 0},
            }) + "\n")
        rc, res = evaluate_finish_gate(contract_arg=contract_path, spans_file_arg=spans_file, repo_root=root)
        assert rc == 0 and res["passed"] is True

        # 6. Out-of-scope edit -> fail
        (root / "README.md").write_text("# modified\n", encoding="utf-8")
        rc, res = evaluate_finish_gate(contract_arg=contract_path, spans_file_arg=spans_file, repo_root=root)
        assert rc == 1 and any(v["type"] == "out_of_scope" for v in res["violations"])

    print("finish-gate self-test PASSED.")
    return 0


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Stop/Finish Gate checking post-edit evidence and TaskContract owns.")
    parser.add_argument("--contract", type=Path, default=None)
    parser.add_argument("--trace-id", default="")
    parser.add_argument("--spans-file", type=Path, default=None)
    parser.add_argument("--repo-root", type=Path, default=None)
    parser.add_argument("--format", choices=("json", "text"), default="json")
    parser.add_argument("--strict", action="store_true")
    parser.add_argument("--self-test", action="store_true")
    return parser.parse_args(argv)


def main(argv: list[str] | None = None) -> int:
    args = parse_args(argv)
    if args.self_test:
        return run_self_test()

    stdin_data = _read_stdin_payload()
    rc, result = evaluate_finish_gate(
        contract_arg=args.contract,
        trace_id_arg=args.trace_id,
        spans_file_arg=args.spans_file,
        repo_root=args.repo_root,
        strict=args.strict,
        stdin_data=stdin_data,
    )
    if args.format == "json":
        print(json.dumps(result, ensure_ascii=False))
    else:
        print(result["reason"])
    return rc


if __name__ == "__main__":
    sys.exit(main())
