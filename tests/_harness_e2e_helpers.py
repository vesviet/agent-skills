"""Opaque-box 4-tier E2E test suite for Wave 3A-3C and Quick Wins deliverables."""

from __future__ import annotations

import ast
from datetime import datetime, timedelta, timezone
from functools import lru_cache
import hashlib
import hmac
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
import time
from typing import Any

_TESTS_DIR = Path(__file__).resolve().parent
if str(_TESTS_DIR) not in sys.path:
    sys.path.insert(0, str(_TESTS_DIR))

from _support import validate_all_clean

import jsonschema
import pytest
import yaml


REPO_ROOT = Path(__file__).resolve().parents[1]
SCRIPTS_DIR = REPO_ROOT / "core" / "scripts"
HOOKS_DIR = SCRIPTS_DIR / "hooks"
POLICIES_DIR = REPO_ROOT / "core" / "policies"
CONTRACTS_DIR = REPO_ROOT / "core" / "contracts"
SCHEMAS_DIR = CONTRACTS_DIR / "schemas"
GOLDEN_TRACES_DIR = REPO_ROOT / "core" / "observability" / "golden-traces"
ROLES_DIR = REPO_ROOT / "core" / "roles"
SKILLS_DIR = REPO_ROOT / "core" / "skills"
WORKFLOWS_DIR = REPO_ROOT / "core" / "workflows"
OVERLAYS_DIR = REPO_ROOT / "overlays"
ADAPTERS_DIR = REPO_ROOT / "adapters"
DOCS_DIR = REPO_ROOT / "docs"
CLI_MJS = REPO_ROOT / "bin" / "agent-skills.mjs"

FINISH_GATE_SCRIPT = HOOKS_DIR / "finish-gate.py"
LOG_TRACE_SPAN_SCRIPT = HOOKS_DIR / "log-trace-span.py"
CHECK_POLICY_SCRIPT = HOOKS_DIR / "check-policy.py"
SESSION_START_SCRIPT = HOOKS_DIR / "session-start.py"
TASK_CONTRACT_SCRIPT = SCRIPTS_DIR / "task-contract.py"
TASK_CONTRACT_SCHEMA = CONTRACTS_DIR / "task-contract.schema.json"
TRACE_SPAN_SCHEMA = SCHEMAS_DIR / "agent-trace-span.json"
AUDIT_DIFF_SCRIPT = SCRIPTS_DIR / "audit-git-diff.py"
REPLAY_GATE_SCRIPT = SCRIPTS_DIR / "replay-trace-gate.py"
EVAL_LIFT_SCRIPT = SCRIPTS_DIR / "eval-skill-lift.py"
PROFILE_SCOPE_SCRIPT = SCRIPTS_DIR / "profile-scope.py"
MEMORY_VAULT_SCRIPT = SCRIPTS_DIR / "manage-memory-vault.py"
DETERMINISTIFY_SCRIPT = SCRIPTS_DIR / "deterministify.py"
SANDBOX_EXEC_SCRIPT = SCRIPTS_DIR / "sandbox-exec.py"
HARNESS_PRESETS_JSON = POLICIES_DIR / "harness-presets.json"

REQUIRED_GITHUB_TOPICS = (
    "agent-harness",
    "harness-engineering",
    "agent-skills",
    "claude-code",
    "antigravity",
    "cursor",
    "codex",
    "a2a",
    "ai-governance",
    "mcp",
)
REQUIRED_PRESETS = ("review", "security-audit", "debug", "backend-api")
CLI_TARGETS = ("antigravity", "claude", "cursor", "codex", "zcode", "generic")
DEFAULT_TRACE_ID = "a1b2c3d4e5f67890123456789abcdef0"


def write_lf(path: Path, content: str) -> Path:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(content, encoding="utf-8", newline="\n")
    return path


def clean_env(base_env: dict[str, str] | None = None, **overrides: str | None) -> dict[str, str]:
    env = dict(base_env if base_env is not None else os.environ)
    for key in (
        "AGENT_TRACE_ID",
        "AGENT_TASK_CONTRACT_PATH",
        "AGENT_DISABLED_HOOKS",
        "AGENT_SIGNING_KEY",
        "AGENT_AUDIT_LOG_PATH",
        "AGENT_ACTIVE_ROLE",
        "AGENT_ACTIVE_ROLE_LEVEL",
        "AGENT_HOOK_PROFILE",
        "AGENT_MEMORY_VAULT_ROOT",
        "AGENT_TOOL_EXIT_CODE",
        "TOOL_EXIT_CODE",
        "CURSOR_TOOL_NAME",
        "TOOL_NAME",
        "CURSOR_FILE_PATH",
        "FILE_PATH",
        "TARGET_FILE",
        "CURSOR_COMMAND",
        "TOOL_COMMAND",
        "GEN_AI_USAGE_INPUT_TOKENS",
        "GEN_AI_USAGE_OUTPUT_TOKENS",
        "GEN_AI_USAGE_REASONING_TOKENS",
    ):
        env.pop(key, None)
    env["PYTHONIOENCODING"] = "utf-8"
    for key, value in overrides.items():
        if value is None:
            env.pop(key, None)
        else:
            env[key] = value
    return env


def extend_env(base_env: dict[str, str], **overrides: str | None) -> dict[str, str]:
    env = dict(base_env)
    env.setdefault("PYTHONIOENCODING", "utf-8")
    for key, value in overrides.items():
        if value is None:
            env.pop(key, None)
        else:
            env[key] = value
    return env


def run_cmd(
    cmd: list[str],
    *,
    cwd: Path | None = None,
    env: dict[str, str] | None = None,
    stdin_data: str | None = None,
    timeout: float = 30.0,
) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        cmd,
        cwd=str(cwd or REPO_ROOT),
        env=env,
        input=stdin_data,
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        check=False,
        timeout=timeout,
    )


def run_py(
    script: Path,
    args: list[str] | None = None,
    *,
    cwd: Path | None = None,
    env: dict[str, str] | None = None,
    stdin_data: str | None = None,
    timeout: float = 30.0,
) -> subprocess.CompletedProcess[str]:
    assert script.is_file(), f"Required deliverable missing: {script}"
    return run_cmd(
        [sys.executable, str(script), *(args or [])],
        cwd=cwd,
        env=env,
        stdin_data=stdin_data,
        timeout=timeout,
    )


def run_node_cli(
    args: list[str],
    *,
    cwd: Path | None = None,
    env: dict[str, str] | None = None,
    timeout: float = 30.0,
) -> subprocess.CompletedProcess[str]:
    assert CLI_MJS.is_file(), f"Missing CLI entrypoint: {CLI_MJS}"
    return run_cmd(
        ["node", str(CLI_MJS), *args],
        cwd=cwd,
        env=env,
        timeout=timeout,
    )


@lru_cache(maxsize=32)
def script_help_text(script_str: str) -> str:
    script = Path(script_str)
    if not script.is_file():
        return ""
    res = run_cmd([sys.executable, str(script), "--help"], cwd=REPO_ROOT, env=clean_env())
    return f"{res.stdout}\n{res.stderr}"


def subcommand_help_text(script: Path, subcommand: str) -> str:
    if not script.is_file():
        return ""
    res = run_cmd([sys.executable, str(script), subcommand, "--help"], cwd=REPO_ROOT, env=clean_env())
    return f"{res.stdout}\n{res.stderr}"


def parse_json_output(raw: str) -> Any:
    text = raw.strip()
    assert text, "Expected non-empty JSON stdout"
    try:
        return json.loads(text)
    except json.JSONDecodeError:
        for line in reversed(text.splitlines()):
            line = line.strip()
            if line.startswith("{") or line.startswith("["):
                return json.loads(line)
        raise


def extract_top_level_json(text: str) -> Any:
    match = re.search(r"^\s*[\[{]", text, flags=re.MULTILINE)
    assert match is not None, f"No JSON payload found in output: {text[:240]}"
    start = text.find(match.group(0).lstrip(), match.start())
    open_ch = text[start]
    close_ch = "]" if open_ch == "[" else "}"
    depth = 0
    in_string = False
    escaped = False
    for idx in range(start, len(text)):
        ch = text[idx]
        if escaped:
            escaped = False
            continue
        if ch == "\\" and in_string:
            escaped = True
            continue
        if ch == '"':
            in_string = not in_string
            continue
        if not in_string:
            if ch == open_ch:
                depth += 1
            elif ch == close_ch:
                depth -= 1
                if depth == 0:
                    return json.loads(text[start : idx + 1])
    raise AssertionError("Unterminated JSON payload")


def init_git_repo(repo_dir: Path) -> None:
    repo_dir.mkdir(parents=True, exist_ok=True)
    for cmd in (
        ["git", "init"],
        ["git", "config", "user.email", "e2e@example.com"],
        ["git", "config", "user.name", "E2E Runner"],
        ["git", "config", "core.autocrlf", "false"],
    ):
        res = run_cmd(cmd, cwd=repo_dir)
        assert res.returncode == 0, f"git setup failed ({cmd}): {res.stderr}"


def git_commit_all(repo_dir: Path, message: str = "chore: fixture commit") -> str:
    add_res = run_cmd(["git", "add", "-A"], cwd=repo_dir)
    assert add_res.returncode == 0, add_res.stderr
    commit_res = run_cmd(["git", "commit", "-m", message], cwd=repo_dir)
    assert commit_res.returncode == 0, f"{commit_res.stdout}\n{commit_res.stderr}"
    rev = run_cmd(["git", "rev-parse", "--short", "HEAD"], cwd=repo_dir)
    assert rev.returncode == 0
    return rev.stdout.strip()


def make_isolated_pack_repo(tmp_path: Path, name: str = "repo") -> tuple[Path, dict[str, str]]:
    repo_dir = tmp_path / name
    init_git_repo(repo_dir)

    policies_dst = repo_dir / "core" / "policies"
    policies_dst.mkdir(parents=True, exist_ok=True)
    for policy_file in ("action-boundaries.yaml", "mcp-tool-map.yaml"):
        shutil.copy2(POLICIES_DIR / policy_file, policies_dst / policy_file)
    if HARNESS_PRESETS_JSON.is_file():
        shutil.copy2(HARNESS_PRESETS_JSON, policies_dst / "harness-presets.json")

    shutil.copy2(REPO_ROOT / "VERSION", repo_dir / "VERSION")
    schemas_dst = repo_dir / "core" / "contracts" / "schemas"
    schemas_dst.mkdir(parents=True, exist_ok=True)
    shutil.copy2(TRACE_SPAN_SCHEMA, schemas_dst / "agent-trace-span.json")
    if TASK_CONTRACT_SCHEMA.is_file():
        shutil.copy2(TASK_CONTRACT_SCHEMA, repo_dir / "core" / "contracts" / "task-contract.schema.json")

    write_lf(repo_dir / "src" / "app.py", "def add(a: int, b: int) -> int:\n    return a + b\n")
    write_lf(
        repo_dir / "tests" / "test_app.py",
        "from src.app import add\n\ndef test_add() -> None:\n    assert add(1, 2) == 3\n",
    )
    write_lf(repo_dir / "docs" / "notes.md", "# Notes\nInitial documentation.\n")
    git_commit_all(repo_dir, "initial fixture")

    env = clean_env(AGENT_SKILLS_ROOT=str(repo_dir))
    return repo_dir, env


def build_task_contract(
    *,
    task_id: str = "task-e2e-001",
    goal: str = "Implement verified scoped change",
    owns: list[str] | None = None,
    forbidden_paths: list[str] | None = None,
    required_checks: list[dict[str, Any]] | None = None,
    acceptance_criteria: list[str] | None = None,
    budgets: dict[str, Any] | None = None,
    trace_id: str | None = DEFAULT_TRACE_ID,
) -> dict[str, Any]:
    contract: dict[str, Any] = {
        "schema_version": "1.0",
        "task_id": task_id,
        "goal": goal,
        "owns": owns if owns is not None else ["src/**", "tests/**"],
        "required_checks": (
            required_checks
            if required_checks is not None
            else [{"name": "unit-tests", "command_pattern": "pytest", "required": True}]
        ),
        "acceptance_criteria": acceptance_criteria if acceptance_criteria is not None else ["All unit tests pass"],
        "budgets": budgets
        if budgets is not None
        else {
            "max_tool_calls": 20,
            "max_consecutive_failures": 3,
            "max_missing_progress_steps": 4,
            "max_tokens": 100000,
            "max_cost_usd": 5.0,
            "hitl_on_budget_warning": True,
        },
    }
    if forbidden_paths is not None:
        contract["forbidden_paths"] = forbidden_paths
    if trace_id is not None:
        contract["trace_id"] = trace_id
    return contract


def write_contract(repo_dir: Path, contract: dict[str, Any], rel_path: str = ".agent/task-contract.json") -> Path:
    target = repo_dir / rel_path
    write_lf(target, json.dumps(contract, indent=2) + "\n")
    return target


def write_span_jsonl(
    repo_dir: Path,
    spans: list[dict[str, Any]],
    trace_id: str = DEFAULT_TRACE_ID,
) -> Path:
    span_file = repo_dir / "core" / "observability" / "spans" / f"{trace_id}.jsonl"
    content = "".join(json.dumps(item) + "\n" for item in spans)
    write_lf(span_file, content)
    return span_file


def make_span(
    *,
    trace_id: str = DEFAULT_TRACE_ID,
    span_id: str = "1000000000000001",
    role: str = "backend-developer",
    operation: str = "execute_tool",
    status: str = "ok",
    tool_name: str = "write_file",
    file_path: str = "src/app.py",
    command: str = "",
    exit_code: int = 0,
    input_tokens: int = 100,
    output_tokens: int = 50,
    reasoning_tokens: int = 0,
    cost_usd: float = 0.002,
    timestamp: datetime | None = None,
) -> dict[str, Any]:
    ts = (timestamp or datetime.now(timezone.utc)).isoformat()
    total_tokens = input_tokens + output_tokens + reasoning_tokens
    attrs: dict[str, Any] = {
        "tool_name": tool_name,
        "exit_code": exit_code,
        "input_tokens": input_tokens,
        "output_tokens": output_tokens,
        "reasoning_tokens": reasoning_tokens,
        "total_tokens": total_tokens,
        "cost_usd": cost_usd,
    }
    if file_path:
        attrs["file_path"] = file_path
    if command:
        attrs["command"] = command
    return {
        "trace_id": trace_id,
        "span_id": span_id,
        "span_kind": "INTERNAL",
        "role": role,
        "operation": operation,
        "start_time": ts,
        "end_time": ts,
        "timestamp": ts,
        "status": status,
        "resource": {"service.name": "agent-skills", "service.version": "5.11.1"},
        "attributes": attrs,
    }


def compute_live_counts() -> dict[str, int]:
    roles = [p for p in ROLES_DIR.glob("*.md") if p.name not in {"README.md", "role-standard.md"}]
    core_skills = list(SKILLS_DIR.glob("*/*/SKILL.md"))
    overlay_skills = list(OVERLAYS_DIR.glob("*/skills/*/SKILL.md"))
    workflows = [p for p in WORKFLOWS_DIR.glob("*.md") if p.name != "README.md"]
    schemas = list(SCHEMAS_DIR.glob("*.json"))
    tree = ast.parse((SCRIPTS_DIR / "validate-all.py").read_text(encoding="utf-8"))
    validators_count = 0
    for node in tree.body:
        if isinstance(node, ast.Assign):
            for target in node.targets:
                if isinstance(target, ast.Name) and target.id == "VALIDATORS" and isinstance(node.value, (ast.Tuple, ast.List)):
                    validators_count = len(node.value.elts)
    return {
        "roles": len(roles),
        "core_skills": len(core_skills),
        "overlay_skills": len(overlay_skills),
        "total_skills": len(core_skills) + len(overlay_skills),
        "workflows": len(workflows),
        "schemas": len(schemas),
        "validators": validators_count,
    }


def invoke_task_contract_validate(repo_dir: Path, env: dict[str, str], contract_path: Path) -> subprocess.CompletedProcess[str]:
    help_txt = script_help_text(str(TASK_CONTRACT_SCRIPT))
    if "validate" in help_txt and "--validate" not in help_txt:
        args = ["validate", "--contract", str(contract_path)]
    elif "--validate" in help_txt:
        args = ["--validate", "--contract", str(contract_path)]
    else:
        args = ["validate", "--contract", str(contract_path)]
    return run_py(TASK_CONTRACT_SCRIPT, args, cwd=repo_dir, env=env)


def invoke_task_contract_show(repo_dir: Path, env: dict[str, str], contract_path: Path | None = None) -> subprocess.CompletedProcess[str]:
    help_txt = script_help_text(str(TASK_CONTRACT_SCRIPT))
    subcmd = "show" if "show" in help_txt else ("inspect" if "inspect" in help_txt else "validate")
    args = [subcmd]
    if contract_path is not None:
        args.extend(["--contract", str(contract_path)])
    if "--format" in help_txt or "--format" in subcommand_help_text(TASK_CONTRACT_SCRIPT, subcmd):
        args.extend(["--format", "json"])
    elif "--json" in help_txt or "--json" in subcommand_help_text(TASK_CONTRACT_SCRIPT, subcmd):
        args.append("--json")
    return run_py(TASK_CONTRACT_SCRIPT, args, cwd=repo_dir, env=env)


def invoke_audit_diff(
    repo_dir: Path,
    env: dict[str, str],
    *,
    contract_path: Path | None = None,
    trace_id: str | None = None,
    audit_log: Path | None = None,
    verify_audit: Path | None = None,
    json_output: bool = True,
) -> subprocess.CompletedProcess[str]:
    help_txt = script_help_text(str(AUDIT_DIFF_SCRIPT))
    args: list[str] = []
    if verify_audit is not None:
        flag = "--verify-audit" if "--verify-audit" in help_txt else "--verify"
        args.extend([flag, str(verify_audit)])
    else:
        if "--staged" in help_txt:
            args.append("--staged")
        if re.search(r"(?<![-\w])--repo-root(?![-\w])", help_txt):
            args.extend(["--repo-root", str(repo_dir)])
        elif re.search(r"(?<![-\w])--repo(?![-\w])", help_txt):
            args.extend(["--repo", str(repo_dir)])
        if contract_path is not None and "--contract" in help_txt:
            args.extend(["--contract", str(contract_path)])
        if trace_id is not None and "--trace-id" in help_txt:
            args.extend(["--trace-id", trace_id])
        if audit_log is not None:
            flag = "--audit-log" if "--audit-log" in help_txt else ("--audit-path" if "--audit-path" in help_txt else "--ocsf-log")
            args.extend([flag, str(audit_log)])
    if json_output:
        if "--format" in help_txt:
            args.extend(["--format", "json"])
        elif "--json" in help_txt:
            args.append("--json")
    return run_py(AUDIT_DIFF_SCRIPT, args, cwd=repo_dir, env=env)


def invoke_replay_gate(
    trace_path: Path,
    env: dict[str, str],
    *,
    max_tokens: int | None = None,
    max_cost_usd: float | None = None,
    max_tool_calls: int | None = None,
) -> subprocess.CompletedProcess[str]:
    help_txt = script_help_text(str(REPLAY_GATE_SCRIPT))
    args: list[str] = []
    if "--trace" in help_txt:
        args.extend(["--trace", str(trace_path)])
    else:
        args.append(str(trace_path))
    if max_tokens is not None:
        if REPLAY_GATE_SCRIPT.is_file():
            assert "--max-tokens" in help_txt, "replay-trace-gate.py missing --max-tokens flag"
        args.extend(["--max-tokens", str(max_tokens)])
    if max_cost_usd is not None:
        if REPLAY_GATE_SCRIPT.is_file():
            assert "--max-cost-usd" in help_txt, "replay-trace-gate.py missing --max-cost-usd flag"
        args.extend(["--max-cost-usd", str(max_cost_usd)])
    if max_tool_calls is not None:
        if REPLAY_GATE_SCRIPT.is_file():
            assert "--max-tool-calls" in help_txt, "replay-trace-gate.py missing --max-tool-calls flag"
        args.extend(["--max-tool-calls", str(max_tool_calls)])
    if "--format" in help_txt:
        args.extend(["--format", "json"])
    return run_py(REPLAY_GATE_SCRIPT, args, cwd=REPO_ROOT, env=env)


def invoke_profile_scope(
    repo_dir: Path,
    env: dict[str, str],
    *,
    config_path: Path | None = None,
    preset: str | None = None,
) -> subprocess.CompletedProcess[str]:
    help_txt = script_help_text(str(PROFILE_SCOPE_SCRIPT))
    args: list[str] = []
    if preset is not None and "--preset" in help_txt:
        args.extend(["--preset", preset])
    if config_path is not None:
        if "--config" in help_txt:
            args.extend(["--config", str(config_path)])
        elif "--repo" in help_txt:
            args.extend(["--repo", str(repo_dir)])
        elif "--root" in help_txt:
            args.extend(["--root", str(repo_dir)])
        else:
            args.append(str(config_path))
    elif "--root" in help_txt and preset is None:
        args.extend(["--root", str(repo_dir)])
    if "--format" in help_txt:
        args.extend(["--format", "json"])
    elif "--json" in help_txt:
        args.append("--json")
    return run_py(PROFILE_SCOPE_SCRIPT, args, cwd=repo_dir, env=env)


def invoke_deterministify(
    rule_input: Path,
    output_file: Path,
    env: dict[str, str],
    *,
    cwd: Path | None = None,
) -> subprocess.CompletedProcess[str]:
    help_txt = script_help_text(str(DETERMINISTIFY_SCRIPT))
    args: list[str] = []
    if "generate" in help_txt:
        gen_help = subcommand_help_text(DETERMINISTIFY_SCRIPT, "generate")
        args.append("generate")
        if "--input" in gen_help:
            args.extend(["--input", str(rule_input)])
        if "--out-test" in gen_help:
            args.extend(["--out-test", str(output_file)])
        elif "--out" in gen_help:
            args.extend(["--out", str(output_file)])
        if "--overwrite" in gen_help:
            args.append("--overwrite")
        if "--json" in gen_help:
            args.append("--json")
    else:
        if "--input" in help_txt:
            args.extend(["--input", str(rule_input)])
        else:
            args.append(str(rule_input))
        if "--out" in help_txt:
            args.extend(["--out", str(output_file)])
        elif "--output" in help_txt:
            args.extend(["--output", str(output_file)])
        if "--format" in help_txt:
            args.extend(["--format", "json"])
    return run_py(DETERMINISTIFY_SCRIPT, args, cwd=cwd or rule_input.parent, env=env)


def invoke_eval_skill_lift(
    fixture_path: Path,
    env: dict[str, str],
) -> subprocess.CompletedProcess[str]:
    help_txt = script_help_text(str(EVAL_LIFT_SCRIPT))
    args: list[str] = []
    if "--mode" in help_txt:
        args.extend(["--mode", "offline"])
    if "--fixtures" in help_txt:
        args.extend(["--fixtures", str(fixture_path)])
    elif "--fixture" in help_txt:
        args.extend(["--fixture", str(fixture_path)])
    else:
        args.append(str(fixture_path))
    if "--format" in help_txt:
        args.extend(["--format", "json"])
    return run_py(EVAL_LIFT_SCRIPT, args, cwd=REPO_ROOT, env=env)


def isolated_home_env(tmp_path: Path, *, drop_home: bool = False) -> tuple[Path, Path, dict[str, str]]:
    home_dir = tmp_path / "isolated_home"
    cwd_dir = tmp_path / "isolated_cwd"
    home_dir.mkdir(parents=True, exist_ok=True)
    cwd_dir.mkdir(parents=True, exist_ok=True)
    if drop_home:
        env = clean_env(HOME=None, USERPROFILE=str(home_dir))
    else:
        env = clean_env(HOME=str(home_dir), USERPROFILE=str(home_dir))
    return home_dir, cwd_dir, env


def _load_valid_roles_and_skills() -> tuple[set[str], set[str]]:
    roles = {p.stem for p in ROLES_DIR.glob("*.md") if p.name not in {"README.md", "role-standard.md"}}
    skills = {p.parent.name for p in SKILLS_DIR.glob("*/*/SKILL.md")} | {
        p.parent.name for p in OVERLAYS_DIR.glob("*/skills/*/SKILL.md")
    }
    return roles, skills


def _extract_file_line_locators(markdown_text: str) -> list[tuple[str, int]]:
    pattern = re.compile(
        r"(?<![A-Za-z0-9_./:-])([A-Za-z0-9_.-]+(?:/[A-Za-z0-9_.-]+)*\.[A-Za-z0-9]+):(\d+)(?!\d)"
    )
    found: list[tuple[str, int]] = []
    for match in pattern.finditer(markdown_text):
        rel_path, line_str = match.group(1), match.group(2)
        if rel_path.startswith("http"):
            continue
        found.append((rel_path, int(line_str)))
    return found


def _extract_github_topics_from_doc(markdown_text: str) -> list[str]:
    section_match = re.search(
        r"(?ims)^#{1,4}[ \t]+[^\n]*topics[^\n]*\n(.*?)(?=^#{1,4}[ \t]|\Z)",
        markdown_text,
    )
    assert section_match is not None, "Missing Topics section in docs/github-metadata.md"
    section = section_match.group(1)

    bullet_topics = re.findall(
        r"(?m)^[ \t]*[-*+][ \t]+`?([A-Za-z0-9][A-Za-z0-9._-]*)`?(?=[ \t]*(?:[-—(]|$|\r?$))",
        section,
    )
    if len(bullet_topics) >= 2:
        return bullet_topics

    for json_match in re.finditer(r"\[[^\]]+\]", section, flags=re.DOTALL):
        try:
            parsed = json.loads(json_match.group(0))
            if isinstance(parsed, list) and all(isinstance(x, str) for x in parsed) and len(parsed) >= 2:
                return [x.strip() for x in parsed]
        except json.JSONDecodeError:
            pass

    for raw_line in section.splitlines():
        line = raw_line.strip()
        if not line or line.startswith("#") or line.startswith("```"):
            continue
        if "," in line:
            cleaned = re.sub(r"[`\"'\[\]]", "", line)
            parts = [p.strip() for p in cleaned.split(",") if p.strip()]
            if len(parts) >= 3 and all(" " not in p for p in parts):
                return parts

    backtick_tokens = re.findall(r"`([A-Za-z0-9][A-Za-z0-9._-]*)`", section)
    if backtick_tokens:
        return backtick_tokens

    raise AssertionError("Could not extract topic list from Topics section in docs/github-metadata.md")
