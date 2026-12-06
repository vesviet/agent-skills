#!/usr/bin/env python3
"""Externalized TaskContract CLI and shared ownership/validation helpers.

Manages `.agent/task-contract.json` against `core/contracts/task-contract.schema.json`
and provides single-source-of-truth path normalization, glob/prefix matching, and
ownership checks for runtime hooks and auditors.
"""

from __future__ import annotations

import argparse
import json
import os
import re
import sys
import tempfile
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

try:
    from jsonschema import Draft202012Validator
except ImportError:  # pragma: no cover
    Draft202012Validator = None  # type: ignore[assignment]

if sys.platform == "win32":
    for _stream in (sys.stdout, sys.stderr):
        if hasattr(_stream, "reconfigure"):
            try:
                _stream.reconfigure(encoding="utf-8", errors="replace")
            except Exception:
                pass


TASK_ID_RE = re.compile(r"^[A-Za-z0-9._-]+$")
TRACE_ID_RE = re.compile(r"^[0-9a-fA-F]{32}$")
WINDOWS_DRIVE_RE = re.compile(r"^[A-Za-z]:[/\\]")
WINDOWS_DRIVE_REL_RE = re.compile(r"^[A-Za-z]:(?![/\\])")
_IS_WINDOWS = sys.platform == "win32" or os.name == "nt"

TOP_LEVEL_KEYS = {
    "schema_version",
    "task_id",
    "goal",
    "owns",
    "forbidden_paths",
    "required_checks",
    "acceptance_criteria",
    "budgets",
    "trace_id",
    "role",
    "created_at",
    "updated_at",
    "notes",
}

REQUIRED_KEYS = (
    "schema_version",
    "task_id",
    "goal",
    "owns",
    "required_checks",
    "acceptance_criteria",
    "budgets",
)

BUDGET_KEYS = {
    "max_tool_calls",
    "max_consecutive_failures",
    "max_missing_progress_steps",
    "max_tokens",
    "max_cost_usd",
    "hitl_on_budget_warning",
}


def pack_root() -> Path:
    env = os.environ.get("AGENT_SKILLS_ROOT", "").strip()
    if env:
        return Path(env)
    return Path(__file__).resolve().parents[2]


def default_schema_path() -> Path:
    return pack_root() / "core" / "contracts" / "task-contract.schema.json"


def resolve_contract_path(
    contract_arg: str | Path | None = None,
    repo_root: Path | None = None,
) -> Path:
    """Resolve TaskContract path: --contract > AGENT_TASK_CONTRACT_PATH > .agent/task-contract.json."""
    if contract_arg is not None and str(contract_arg).strip():
        return Path(contract_arg)
    env_path = os.environ.get("AGENT_TASK_CONTRACT_PATH", "").strip()
    if env_path:
        return Path(env_path)
    base = repo_root if repo_root is not None else Path.cwd()
    return base / ".agent" / "task-contract.json"


def _resolve_clean_path(path: Path) -> Path:
    """Resolve a path and strip Win32 extended-length prefix for drive paths."""
    candidate = path
    if _IS_WINDOWS:
        raw_str = str(candidate)
        posix_str = raw_str.replace("\\", "/")
        if posix_str.lower().startswith("//?/") and WINDOWS_DRIVE_RE.match(raw_str[4:]):
            candidate = Path(raw_str[4:])
    resolved = candidate.resolve()
    if _IS_WINDOWS:
        res_str = str(resolved)
        res_posix = res_str.replace("\\", "/")
        if res_posix.lower().startswith("//?/") and WINDOWS_DRIVE_RE.match(res_str[4:]):
            resolved = Path(res_str[4:])
    return resolved


def normalize_rel_path(
    raw_path: str,
    repo_root: Path | None = None,
) -> tuple[str | None, str | None]:
    """Normalize a path to POSIX relative form, rejecting escapes outside repo_root."""
    if not isinstance(raw_path, str):
        return None, "path must be a string"
    cleaned = raw_path.strip()
    if not cleaned:
        return None, "empty path"
    if WINDOWS_DRIVE_REL_RE.match(cleaned):
        return None, "drive-relative path is not allowed"

    posix_raw = cleaned.replace("\\", "/")
    if posix_raw.startswith("//./"):
        return None, f"Win32 device path is not allowed: {raw_path}"

    if posix_raw.startswith("//?/"):
        if repo_root is None:
            return None, f"absolute path requires repo_root: {raw_path}"
        if not _IS_WINDOWS:
            return None, f"path escapes repo_root: {raw_path}"
        after_ext = cleaned[4:]
        after_posix = posix_raw[4:]
        if after_posix.lower().startswith("unc/"):
            cleaned_abs = "\\\\" + after_ext[4:]
        elif WINDOWS_DRIVE_RE.match(after_ext):
            cleaned_abs = after_ext
        else:
            return None, f"invalid Win32 extended path: {raw_path}"
        try:
            root_clean = _resolve_clean_path(repo_root)
            cand_resolved = _resolve_clean_path(Path(cleaned_abs))
            rel = cand_resolved.relative_to(root_clean)
        except (OSError, ValueError):
            return None, f"path escapes repo_root: {raw_path}"
        rel_str = rel.as_posix()
        return (rel_str, None) if rel_str else (".", None)

    is_abs = (
        Path(cleaned).is_absolute()
        or posix_raw.startswith("/")
        or bool(WINDOWS_DRIVE_RE.match(cleaned))
    )

    if is_abs:
        if repo_root is None:
            return None, f"absolute path requires repo_root: {raw_path}"
        try:
            root_clean = _resolve_clean_path(repo_root)
            cand_resolved = _resolve_clean_path(Path(cleaned))
            rel = cand_resolved.relative_to(root_clean)
        except (OSError, ValueError):
            return None, f"path escapes repo_root: {raw_path}"
        rel_str = rel.as_posix()
        return (rel_str, None) if rel_str else (".", None)

    parts: list[str] = []
    for seg in posix_raw.split("/"):
        if not seg or seg == ".":
            continue
        if seg == "..":
            if not parts:
                return None, f"path traversal escapes repo_root: {raw_path}"
            parts.pop()
        else:
            parts.append(seg)

    if not parts:
        return ".", None
    rel_norm = "/".join(parts)
    if WINDOWS_DRIVE_REL_RE.match(rel_norm) or re.match(r"^[A-Za-z]:", parts[0]):
        return None, "drive-relative path is not allowed"
    if repo_root is not None:
        try:
            root_clean = _resolve_clean_path(repo_root)
            cand_resolved = _resolve_clean_path(root_clean / rel_norm)
            rel = cand_resolved.relative_to(root_clean)
        except (OSError, ValueError, RuntimeError):
            return None, f"path escapes repo_root: {raw_path}"
        rel_str = rel.as_posix()
        return (rel_str, None) if rel_str else (".", None)
    return rel_norm, None


def _glob_to_regex(pattern: str, case_insensitive: bool = _IS_WINDOWS) -> re.Pattern[str]:
    regex_parts: list[str] = ["^"]
    i = 0
    n = len(pattern)
    while i < n:
        ch = pattern[i]
        if ch == "*":
            if i + 1 < n and pattern[i + 1] == "*":
                if i + 2 < n and pattern[i + 2] == "/":
                    regex_parts.append("(?:.+/)?")
                    i += 3
                    continue
                regex_parts.append(".*")
                i += 2
                continue
            regex_parts.append("[^/]*")
            i += 1
        elif ch == "?":
            regex_parts.append("[^/]")
            i += 1
        elif ch == "[":
            end = pattern.find("]", i + 1)
            if end == -1:
                regex_parts.append(re.escape(ch))
                i += 1
            else:
                cls_body = pattern[i + 1 : end]
                if cls_body.startswith("!"):
                    cls_body = "^" + cls_body[1:]
                if not cls_body or cls_body == "^":
                    regex_parts.append(re.escape(ch))
                    i += 1
                else:
                    try:
                        re.compile(f"[{cls_body}]")
                    except re.error:
                        regex_parts.append(re.escape(ch))
                        i += 1
                    else:
                        regex_parts.append(f"[{cls_body}]")
                        i = end + 1
        else:
            regex_parts.append(re.escape(ch))
            i += 1
    regex_parts.append("$")
    flags = re.IGNORECASE if case_insensitive else 0
    try:
        return re.compile("".join(regex_parts), flags)
    except re.error:
        return re.compile(f"^{re.escape(pattern)}$", flags)


def match_glob_or_prefix(rel_path: str, pattern: str) -> bool:
    """Match a normalized POSIX path against a glob or directory-prefix pattern."""
    norm_path = rel_path.strip().replace("\\", "/")
    while norm_path.startswith("./"):
        norm_path = norm_path[2:]
    norm_pat = pattern.strip().replace("\\", "/")
    while norm_pat.startswith("./"):
        norm_pat = norm_pat[2:]

    if _IS_WINDOWS:
        norm_path = norm_path.lower()
        norm_pat = norm_pat.lower()

    if not norm_path or not norm_pat:
        return False
    if norm_pat in {"*", "**", "**/*"}:
        return True
    if norm_pat.endswith("/"):
        prefix = norm_pat.rstrip("/")
        return norm_path == prefix or norm_path.startswith(prefix + "/")
    if not any(meta in norm_pat for meta in ("*", "?", "[")):
        return norm_path == norm_pat or norm_path.startswith(norm_pat + "/")
    return bool(_glob_to_regex(norm_pat).fullmatch(norm_path))


def check_path_ownership(
    contract: dict[str, Any],
    file_path: str,
    repo_root: Path | None = None,
) -> dict[str, Any]:
    """Evaluate a path against forbidden_paths (precedence) and owns."""
    norm, err = normalize_rel_path(file_path, repo_root=repo_root)
    if err or not norm or norm == ".":
        return {
            "allowed": False,
            "path": file_path,
            "matched_pattern": None,
            "violation": "invalid_or_escaping_path",
            "reason": err or "empty path",
        }

    for pat in contract.get("forbidden_paths") or []:
        if isinstance(pat, str) and match_glob_or_prefix(norm, pat):
            return {
                "allowed": False,
                "path": norm,
                "matched_pattern": pat,
                "violation": "forbidden_path",
                "reason": f"Path '{norm}' matches forbidden pattern '{pat}'",
            }

    owns = contract.get("owns") or []
    if not owns:
        return {
            "allowed": True,
            "path": norm,
            "matched_pattern": None,
            "violation": None,
            "reason": "No owns constraints configured",
        }

    for pat in owns:
        if isinstance(pat, str) and match_glob_or_prefix(norm, pat):
            return {
                "allowed": True,
                "path": norm,
                "matched_pattern": pat,
                "violation": None,
                "reason": f"Path '{norm}' matches owns pattern '{pat}'",
            }

    return {
        "allowed": False,
        "path": norm,
        "matched_pattern": None,
        "violation": "owns_violation",
        "reason": f"Path '{norm}' is outside TaskContract owns: {owns}",
    }


def _is_nonempty_str(val: Any) -> bool:
    return isinstance(val, str) and len(val) >= 1


def _is_strict_int(val: Any) -> bool:
    return isinstance(val, int) and not isinstance(val, bool)


def validate_contract_data(
    data: Any,
    schema_path: Path | None = None,
) -> tuple[bool, list[str]]:
    """Validate a TaskContract dict via structural checks and Draft 2020-12 schema."""
    errors: list[str] = []
    if not isinstance(data, dict):
        return False, ["root must be a JSON object"]

    for req in REQUIRED_KEYS:
        if req not in data:
            errors.append(f"missing required field '{req}'")

    unknown = sorted(set(data.keys()) - TOP_LEVEL_KEYS)
    if unknown:
        errors.append(f"unknown top-level fields: {unknown}")

    if "schema_version" in data and data["schema_version"] != "1.0":
        errors.append("schema_version must be '1.0'")

    if "task_id" in data:
        tid = data["task_id"]
        if not _is_nonempty_str(tid) or not TASK_ID_RE.match(tid):
            errors.append("task_id must match ^[A-Za-z0-9._-]+$")

    if "goal" in data and not _is_nonempty_str(data["goal"]):
        errors.append("goal must be a non-empty string")

    if "owns" in data:
        owns = data["owns"]
        if not isinstance(owns, list) or len(owns) < 1 or not all(_is_nonempty_str(x) for x in owns):
            errors.append("owns must be a non-empty array of non-empty strings")

    if "forbidden_paths" in data:
        fp = data["forbidden_paths"]
        if not isinstance(fp, list) or not all(_is_nonempty_str(x) for x in fp):
            errors.append("forbidden_paths must be an array of non-empty strings")

    if "required_checks" in data:
        rc = data["required_checks"]
        if not isinstance(rc, list):
            errors.append("required_checks must be an array")
        else:
            for idx, item in enumerate(rc):
                if isinstance(item, str):
                    if not item:
                        errors.append(f"required_checks[{idx}] must be non-empty")
                elif isinstance(item, dict):
                    allowed_item_keys = {"name", "command_pattern", "required"}
                    extra_item = sorted(set(item.keys()) - allowed_item_keys)
                    if extra_item:
                        errors.append(f"required_checks[{idx}] has unknown keys: {extra_item}")
                    if not _is_nonempty_str(item.get("name")):
                        errors.append(f"required_checks[{idx}].name must be non-empty string")
                    if not _is_nonempty_str(item.get("command_pattern")):
                        errors.append(f"required_checks[{idx}].command_pattern must be non-empty string")
                    if "required" in item and not isinstance(item["required"], bool):
                        errors.append(f"required_checks[{idx}].required must be boolean")
                else:
                    errors.append(f"required_checks[{idx}] must be string or object")

    if "acceptance_criteria" in data:
        ac = data["acceptance_criteria"]
        if not isinstance(ac, list) or not all(_is_nonempty_str(x) for x in ac):
            errors.append("acceptance_criteria must be an array of non-empty strings")

    if "budgets" in data:
        budgets = data["budgets"]
        if not isinstance(budgets, dict):
            errors.append("budgets must be an object")
        else:
            extra_b = sorted(set(budgets.keys()) - BUDGET_KEYS)
            if extra_b:
                errors.append(f"budgets has unknown fields: {extra_b}")
            for int_key in (
                "max_tool_calls",
                "max_consecutive_failures",
                "max_missing_progress_steps",
                "max_tokens",
            ):
                if int_key in budgets:
                    val = budgets[int_key]
                    if not _is_strict_int(val) or val < 1:
                        errors.append(f"budgets.{int_key} must be an integer >= 1")
            if "max_cost_usd" in budgets:
                val = budgets["max_cost_usd"]
                if isinstance(val, bool) or not isinstance(val, (int, float)) or val < 0:
                    errors.append("budgets.max_cost_usd must be a number >= 0")
            if "hitl_on_budget_warning" in budgets and not isinstance(budgets["hitl_on_budget_warning"], bool):
                errors.append("budgets.hitl_on_budget_warning must be boolean")

    if "trace_id" in data:
        tr = data["trace_id"]
        if not isinstance(tr, str) or not TRACE_ID_RE.match(tr):
            errors.append("trace_id must be a 32-hex string")

    for opt_str in ("role", "created_at", "updated_at"):
        if opt_str in data and not _is_nonempty_str(data[opt_str]):
            errors.append(f"{opt_str} must be a non-empty string")
    if "notes" in data and not isinstance(data["notes"], str):
        errors.append("notes must be a string")

    resolved_schema = schema_path if schema_path is not None else default_schema_path()
    if Draft202012Validator is not None and resolved_schema.is_file():
        try:
            schema = json.loads(resolved_schema.read_text(encoding="utf-8"))
            validator = Draft202012Validator(schema)
            for err in validator.iter_errors(data):
                msg = f"schema: {err.message}"
                if msg not in errors:
                    errors.append(msg)
        except Exception as exc:  # pragma: no cover
            errors.append(f"schema load error: {exc}")

    return (len(errors) == 0), errors


def load_contract(path: Path, validate: bool = True) -> dict[str, Any]:
    """Read and optionally validate a TaskContract JSON file."""
    if not path.is_file():
        raise FileNotFoundError(f"TaskContract not found: {path}")
    raw = path.read_text(encoding="utf-8")
    data = json.loads(raw)
    if validate:
        ok, errs = validate_contract_data(data)
        if not ok:
            raise ValueError("; ".join(errs))
    return data


def _emit(payload: dict[str, Any], fmt: str) -> None:
    if fmt == "json":
        print(json.dumps(payload, indent=2, ensure_ascii=False))
    else:
        status = "OK" if payload.get("valid", payload.get("allowed", payload.get("ok", True))) else "ERROR"
        msg = payload.get("message") or payload.get("reason") or status
        print(msg)


def cmd_init(args: argparse.Namespace) -> int:
    repo_root = args.repo_root or Path.cwd()
    target = resolve_contract_path(args.contract, repo_root)
    if target.exists() and not args.force:
        _emit(
            {"ok": False, "path": str(target), "message": f"TaskContract already exists: {target} (use --force to overwrite)"},
            args.format,
        )
        return 1

    now_iso = datetime.now(timezone.utc).replace(microsecond=0).isoformat().replace("+00:00", "Z")
    contract: dict[str, Any] = {
        "schema_version": "1.0",
        "task_id": args.task_id,
        "goal": args.goal,
        "owns": list(args.owns),
        "forbidden_paths": list(args.forbidden_paths or []),
        "required_checks": list(args.required_checks or []),
        "acceptance_criteria": list(args.acceptance_criteria or []),
        "budgets": {
            "max_tool_calls": args.max_tool_calls,
            "max_consecutive_failures": args.max_consecutive_failures,
            "max_missing_progress_steps": args.max_missing_progress_steps,
            "max_tokens": args.max_tokens,
            "max_cost_usd": args.max_cost_usd,
            "hitl_on_budget_warning": args.hitl_on_budget_warning,
        },
        "created_at": now_iso,
        "updated_at": now_iso,
    }
    if args.trace_id:
        contract["trace_id"] = args.trace_id
    if args.role:
        contract["role"] = args.role
    if args.notes:
        contract["notes"] = args.notes

    ok, errs = validate_contract_data(contract)
    if not ok:
        _emit(
            {"ok": False, "path": str(target), "errors": errs, "message": "Invalid TaskContract: " + "; ".join(errs)},
            args.format,
        )
        return 1

    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(json.dumps(contract, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    _emit(
        {"ok": True, "path": str(target), "contract": contract, "message": f"Initialized TaskContract at {target}"},
        args.format,
    )
    return 0


def cmd_validate(args: argparse.Namespace) -> int:
    repo_root = args.repo_root or Path.cwd()
    target = resolve_contract_path(args.contract, repo_root)
    if not target.is_file():
        _emit(
            {"valid": False, "path": str(target), "errors": ["file not found"], "message": f"TaskContract not found: {target}"},
            args.format,
        )
        return 1
    try:
        data = json.loads(target.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        _emit(
            {"valid": False, "path": str(target), "errors": [str(exc)], "message": f"Failed to parse TaskContract JSON: {exc}"},
            args.format,
        )
        return 2

    ok, errs = validate_contract_data(data)
    _emit(
        {
            "valid": ok,
            "path": str(target),
            "errors": errs,
            "message": f"TaskContract valid: {target}" if ok else "TaskContract invalid: " + "; ".join(errs),
        },
        args.format,
    )
    return 0 if ok else 1


def cmd_show(args: argparse.Namespace) -> int:
    repo_root = args.repo_root or Path.cwd()
    target = resolve_contract_path(args.contract, repo_root)
    try:
        data = load_contract(target, validate=False)
    except FileNotFoundError:
        _emit({"ok": False, "path": str(target), "message": f"TaskContract not found: {target}"}, args.format)
        return 1
    except (OSError, json.JSONDecodeError) as exc:
        _emit({"ok": False, "path": str(target), "message": f"Error reading TaskContract: {exc}"}, args.format)
        return 1

    if args.format == "json":
        print(json.dumps(data, indent=2, ensure_ascii=False))
    else:
        print(f"task_id: {data.get('task_id')}")
        print(f"goal: {data.get('goal')}")
        print(f"owns: {data.get('owns')}")
        print(f"forbidden_paths: {data.get('forbidden_paths', [])}")
        print(f"required_checks: {data.get('required_checks')}")
        print(f"budgets: {data.get('budgets')}")
    return 0


def cmd_check_owns(args: argparse.Namespace) -> int:
    repo_root = args.repo_root or Path.cwd()
    target = resolve_contract_path(args.contract, repo_root)
    try:
        contract = load_contract(target, validate=True)
    except Exception as exc:
        _emit({"allowed": False, "path": str(target), "message": f"TaskContract error: {exc}"}, args.format)
        return 1

    candidates = list(args.paths or []) + list(args.files or [])
    if not candidates:
        _emit({"allowed": False, "message": "No paths provided to check-owns"}, args.format)
        return 1

    results = [check_path_ownership(contract, p, repo_root=repo_root) for p in candidates]
    all_allowed = all(r["allowed"] for r in results)
    payload = {
        "allowed": all_allowed,
        "contract": str(target),
        "results": results,
        "message": (
            f"All {len(results)} path(s) allowed by TaskContract owns"
            if all_allowed
            else "; ".join(r["reason"] for r in results if not r["allowed"])
        ),
    }
    _emit(payload, args.format)
    return 0 if all_allowed else 1


def run_self_test() -> int:
    """Exercise TaskContract lifecycle and ownership rules inside a temporary directory."""
    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp)
        contract_path = root / ".agent" / "task-contract.json"

        assert resolve_contract_path(None, root) == contract_path
        prev_env = os.environ.get("AGENT_TASK_CONTRACT_PATH")
        try:
            env_file = root / "custom-contract.json"
            os.environ["AGENT_TASK_CONTRACT_PATH"] = str(env_file)
            assert resolve_contract_path(None, root) == env_file
            explicit = root / "explicit.json"
            assert resolve_contract_path(explicit, root) == explicit
        finally:
            if prev_env is None:
                os.environ.pop("AGENT_TASK_CONTRACT_PATH", None)
            else:
                os.environ["AGENT_TASK_CONTRACT_PATH"] = prev_env

        init_args = argparse.Namespace(
            task_id="wave3a-test",
            goal="Verify TaskContract lifecycle",
            owns=["src/**", "tests/test_wave3a*.py"],
            forbidden_paths=["src/secrets/**", ".env*"],
            required_checks=["pytest"],
            acceptance_criteria=["All tests pass"],
            max_tool_calls=50,
            max_consecutive_failures=3,
            max_missing_progress_steps=4,
            max_tokens=100000,
            max_cost_usd=2.5,
            hitl_on_budget_warning=True,
            trace_id="4bf92f3577b34da6a3ce929d0e0e4736",
            role="backend-developer",
            notes=None,
            contract=str(contract_path),
            repo_root=root,
            force=False,
            format="json",
        )
        assert cmd_init(init_args) == 0
        assert cmd_init(init_args) == 1

        data = load_contract(contract_path, validate=True)
        ok, errs = validate_contract_data(data)
        assert ok and not errs

        bad_data = dict(data)
        bad_data["owns"] = []
        bad_ok, _ = validate_contract_data(bad_data)
        assert not bad_ok

        assert check_path_ownership(data, "src/app.py", root)["allowed"] is True
        assert check_path_ownership(data, r"src\nested\util.py", root)["allowed"] is True
        assert check_path_ownership(data, "tests/test_wave3a_runtime_gates.py", root)["allowed"] is True
        assert check_path_ownership(data, "src/secrets/key.pem", root)["allowed"] is False
        assert check_path_ownership(data, "README.md", root)["allowed"] is False
        assert check_path_ownership(data, "../outside.py", root)["allowed"] is False

    print("task-contract self-test PASSED.")
    return 0


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Manage externalized TaskContract files.")
    parser.add_argument("--self-test", action="store_true", help="Run isolated self-test in temp dir.")
    sub = parser.add_subparsers(dest="command")

    p_init = sub.add_parser("init", help="Create a new TaskContract file.")
    p_init.add_argument("--task-id", required=True)
    p_init.add_argument("--goal", required=True)
    p_init.add_argument("--owns", nargs="+", required=True)
    p_init.add_argument("--forbidden-paths", nargs="*", default=[])
    p_init.add_argument("--required-checks", nargs="*", default=[])
    p_init.add_argument("--acceptance-criteria", nargs="*", default=[])
    p_init.add_argument("--max-tool-calls", type=int, default=100)
    p_init.add_argument("--max-consecutive-failures", type=int, default=3)
    p_init.add_argument("--max-missing-progress-steps", type=int, default=5)
    p_init.add_argument("--max-tokens", type=int, default=200000)
    p_init.add_argument("--max-cost-usd", type=float, default=5.0)
    p_init.add_argument(
        "--hitl-on-budget-warning",
        action=argparse.BooleanOptionalAction,
        default=True,
    )
    p_init.add_argument("--trace-id", default=None)
    p_init.add_argument("--role", default=None)
    p_init.add_argument("--notes", default=None)
    p_init.add_argument("--contract", default=None)
    p_init.add_argument("--repo-root", type=Path, default=None)
    p_init.add_argument("--force", action="store_true")
    p_init.add_argument("--format", choices=("text", "json"), default="json")

    p_val = sub.add_parser("validate", help="Validate a TaskContract file.")
    p_val.add_argument("--contract", default=None)
    p_val.add_argument("--repo-root", type=Path, default=None)
    p_val.add_argument("--format", choices=("text", "json"), default="json")

    p_show = sub.add_parser("show", help="Display a TaskContract file.")
    p_show.add_argument("--contract", default=None)
    p_show.add_argument("--repo-root", type=Path, default=None)
    p_show.add_argument("--format", choices=("json", "text"), default="json")

    p_owns = sub.add_parser("check-owns", help="Check whether paths satisfy TaskContract owns.")
    p_owns.add_argument("paths", nargs="*")
    p_owns.add_argument("--files", nargs="*", default=[])
    p_owns.add_argument("--contract", default=None)
    p_owns.add_argument("--repo-root", type=Path, default=None)
    p_owns.add_argument("--format", choices=("text", "json"), default="json")

    return parser


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    if args.self_test:
        return run_self_test()
    if args.command == "init":
        return cmd_init(args)
    if args.command == "validate":
        return cmd_validate(args)
    if args.command == "show":
        return cmd_show(args)
    if args.command == "check-owns":
        return cmd_check_owns(args)
    parser.print_help()
    return 1


if __name__ == "__main__":
    sys.exit(main())
