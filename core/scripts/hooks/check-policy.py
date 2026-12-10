#!/usr/bin/env python3
"""Cursor/Antigravity hook: check tool action against action-boundaries.yaml.

Resolution order:
  1. Check destructive_patterns in mcp-tool-map.yaml (highest priority)
  2. Look up tool name in tool_actions mapping in mcp-tool-map.yaml
  3. Fallback: infer from tool name keywords

2026 upgrades (T1):
- text/json/sarif output modes (SARIF 2.1.0 for GitHub Code Scanning)
- Exit code convention: 0=allowed, 1=policy violation (denied), 2=approval required
- W3C Trace Context trace_id propagation in JSON/SARIF output
- AGENT_ACTIVE_ROLE_LEVEL env var for tier-aware policy checks:
    * read_only        - downgrade every non-allowed verdict to denied (block writes)
    * supervised       - leave requires_approval as requires_approval (default)
    * unsupervised     - no change
- --emit-audit flag writes a policy_decision.json (OCSF 99001) next to the audit log path
  so the action-boundaries audit trail in action-boundaries.yaml is actually emitted

2026 upgrades (T2):
- Audit log includes command hash and trace_id
- --audit-path overrides the audit output path
- Level downgrade is logged in the result dict for downstream consumers
"""

from __future__ import annotations

import argparse
import copy
import importlib.util
import json
import os
import re
import shlex
import subprocess
import sys
import tempfile
from pathlib import Path
from typing import Any

if sys.platform == "win32":
    for _stream in (sys.stdout, sys.stderr):
        if hasattr(_stream, "reconfigure"):
            try:
                _stream.reconfigure(encoding="utf-8", errors="replace")
            except Exception:
                pass

try:
    import yaml
except ImportError:
    yaml = None  # type: ignore


TOOL_NAME = "agent-pack-policy-hook"
TOOL_VERSION = "4.0.0"


def pack_root() -> Path:
    env = os.environ.get("AGENT_SKILLS_ROOT")
    if env:
        return Path(env)
    return Path(__file__).resolve().parents[3]


def _parse_scalar(value: str) -> str:
    value = value.strip()
    if len(value) >= 2 and value[0] == value[-1] and value[0] in ("\"", "'"):
        return value[1:-1]
    return value


def _parse_yaml_minimal(text: str) -> dict:
    """Parse the mapping/list YAML subset used by the bundled policy files."""
    lines = []
    for raw_line in text.splitlines():
        stripped = raw_line.strip()
        if not stripped or stripped.startswith("#"):
            continue
        lines.append((len(raw_line) - len(raw_line.lstrip(" ")), stripped))

    def parse_node(index: int, indent: int):
        if index >= len(lines) or lines[index][0] < indent:
            return None, index
        is_list = lines[index][0] == indent and lines[index][1].startswith("- ")
        value: dict | list = [] if is_list else {}

        while index < len(lines) and lines[index][0] == indent:
            _, content = lines[index]
            if is_list:
                if not content.startswith("- "):
                    break
                item = content[2:].strip()
                if ":" in item:
                    key, raw_value = item.split(":", 1)
                    entry = {key.strip(): _parse_scalar(raw_value)}
                    index += 1
                    if index < len(lines) and lines[index][0] > indent:
                        child, index = parse_node(index, lines[index][0])
                        if isinstance(child, dict):
                            entry.update(child)
                    value.append(entry)
                    continue
                value.append(_parse_scalar(item))
                index += 1
                continue

            if ":" not in content:
                index += 1
                continue
            key, raw_value = content.split(":", 1)
            key = key.strip()
            raw_value = raw_value.strip()
            index += 1
            if raw_value:
                value[key] = _parse_scalar(raw_value)
            elif index < len(lines) and lines[index][0] > indent:
                child, index = parse_node(index, lines[index][0])
                value[key] = child
            else:
                value[key] = {}
        return value, index

    parsed, _ = parse_node(0, 0)
    return parsed if isinstance(parsed, dict) else {}


_POLICY_CACHE: dict[str, tuple[int, dict]] = {}


def load_yaml(path: Path) -> dict:
    key = str(path.resolve())
    try:
        mtime_ns = path.stat().st_mtime_ns
    except OSError:
        mtime_ns = -1
    cached = _POLICY_CACHE.get(key)
    if cached is not None and cached[0] == mtime_ns:
        return copy.deepcopy(cached[1])
    text = path.read_text(encoding="utf-8")
    parsed = (yaml.safe_load(text) or {}) if yaml else _parse_yaml_minimal(text)
    _POLICY_CACHE[key] = (mtime_ns, parsed)
    return copy.deepcopy(parsed)


def load_boundaries(root: Path) -> dict:
    path = root / "core" / "policies" / "action-boundaries.yaml"
    if not path.is_file():
        return {}
    data = load_yaml(path)
    return data.get("roles", {})


def load_mcp_tool_map(root: Path) -> dict:
    path = root / "core" / "policies" / "mcp-tool-map.yaml"
    if not path.is_file():
        return {}
    return load_yaml(path)


DESTRUCTIVE_COMMAND_REGEXES: tuple[tuple[re.Pattern[str], str], ...] = (
    (re.compile(r"(?:^|[;&|\r\n]\s*)rm\b(?=[^\n;|&]*(?:\s-(?:[a-zA-Z]*[rR][a-zA-Z]*|-recursive)\b))"), "delete_file"),
    (re.compile(r"\b(?:remove-item|ri)\b(?=[^\n;|&]*(?:\s-(?:recurse|force|r|fo)\b))", re.IGNORECASE), "delete_file"),
    (re.compile(r"\bchmod\b(?:\s+-[A-Za-z]+)*\s+0?777\b"), "modify_environment_config"),
    (re.compile(r"\bshutil\.rmtree\s*\("), "delete_file"),
    (re.compile(r"\bfind\b[^\n;|&]*\s-delete\b"), "delete_file"),
    (re.compile(r"\bdocker\s+(?:system|volume)\s+prune\b", re.IGNORECASE), "drop_storage_volume"),
    (
        re.compile(
            r"\bcurl\b[^\n;|&]*(?:\s-X\s*DELETE\b|\s(?:-d|--data|--data-binary|--data-raw)\s+@|\s(?:-T|--upload-file)\b|\s-F\s+\S*@)",
            re.IGNORECASE,
        ),
        "export_data_egress",
    ),
)


def _is_simple_echo(command: str) -> bool:
    """Return True for pure output echo commands with zero shell chaining or substitution."""
    raw = command or ""
    if "\n" in raw or "\r" in raw:
        return False
    stripped = raw.strip()
    low = stripped.lower()
    if not (low.startswith("echo ") or low.startswith("write-output ")):
        return False
    if stripped.endswith("\\"):
        return False
    return not any(tok in stripped for tok in ("|", "&", ";", ">", "<", "`", "$(", "${"))


def map_tool_to_action(
    tool_name: str,
    command: str,
    mcp_map: dict,
    disabled_hooks: set[str] | None = None,
) -> str:
    """Resolve tool name + command to a policy action ID.

    Order:
      1. destructive_patterns & regex matchers (highest priority unless simple echo)
      2. tool_actions lookup by tool_name
      3. Dynamic regex patterns in mcp_tool_routing.prefix_patterns
      4. Generic remote MCP call fallback
      5. Keyword fallback heuristics
      6. Fail-closed default action (mcp_tool_routing.default_action or 'requires_approval')
    """
    cmd_raw = command or ""
    cmd_lower = cmd_raw.strip().lower()
    tool_lower = (tool_name or "").strip().lower()
    dis = disabled_hooks or set()

    if not _is_simple_echo(cmd_raw):
        # 1. Check destructive patterns in command line (highest priority)
        if any(p in cmd_lower for p in ("rm -rf", "rm -r", "rmdir", "del /f", "del /s")):
            return "delete_file"

        # Highest priority: check git hook bypass flags before standard actions
        if not is_hook_disabled("block-no-verify", dis) and not is_hook_disabled("no-verify", dis):
            if check_git_hook_bypass(command):
                return "bypass_ai_guardrail"

        for regex, action_id in DESTRUCTIVE_COMMAND_REGEXES:
            if regex.search(cmd_raw):
                return action_id

        for entry in mcp_map.get("destructive_patterns", []):
            raw_pat = entry.get("pattern", "")
            pattern = raw_pat.lower()
            if pattern and pattern in cmd_lower:
                if raw_pat == "git branch -D" and "git branch -D" not in cmd_raw:
                    continue
                # Skip hook bypass patterns if block-no-verify is explicitly disabled
                if entry.get("action") == "bypass_ai_guardrail" and (
                    is_hook_disabled("block-no-verify", dis) or is_hook_disabled("no-verify", dis)
                ):
                    continue
                # If the pattern is coarse "git push", but the tool is an explicit git_push prefix tool
                # and not a force push, defer to the prefix pattern action (git_push)
                if pattern == "git push" and tool_lower.startswith("git_push_") and not any(
                    p in cmd_lower for p in ("--force", "-f", ":main", ":master")
                ):
                    continue
                return entry.get("action", "run_build")

    # 2. Direct tool_actions lookup
    tool_actions = mcp_map.get("tool_actions", {})
    if tool_lower in tool_actions:
        return tool_actions[tool_lower]

    # Direct action verb check if tool name is already a policy action
    known_actions = mcp_map.get("known_actions")
    if known_actions and tool_lower in known_actions:
        return tool_lower
    if tool_lower in {
        "verify_svid_token",
        "execute_stateless_mcp",
        "export_data_egress",
        "load_jit_skill",
        "spill_context_disk",
        "emit_ocsf_audit",
    }:
        return tool_lower

    # 3. Dynamic <domain>_<action> prefix resolution
    routing = mcp_map.get("mcp_tool_routing", {})
    for entry in routing.get("prefix_patterns", []):
        regex = entry.get("pattern", "")
        if regex:
            try:
                if re.search(regex, tool_lower):
                    return entry.get("action", "requires_approval")
            except re.error:
                continue

    # 4. Remote MCP generic call fallback
    if tool_lower in ("mcp_call", "call_mcp_tool", "execute_stateless_mcp"):
        return routing.get("default_action", "requires_approval")

    # 5. Keyword heuristics
    if any(kw in tool_lower for kw in ("read", "grep", "search", "find", "fetch", "get")):
        return "read_file"
    if any(kw in tool_lower for kw in ("delete", "remove", "rm")):
        return "delete_file"
    if any(kw in tool_lower for kw in ("create",)):
        return "create_file"
    if any(kw in tool_lower for kw in ("write", "edit", "update", "save")):
        return "write_file"

    # 6. Fail-closed default action
    return routing.get("default_action", "requires_approval")


READ_ONLY_ACTIONS = {
    "read_file",
    "search_code",
    "read_database",
    "emit_ocsf_audit",
    "query_db",
    "verify_svid_token",
}


def check_action(role: str, action: str, boundaries: dict, role_level: str = "supervised") -> tuple:
    """Return (decision, level_modifier) where decision is 'allowed', 'requires_approval',
    or 'denied', and level_modifier is one of 'none', 'downgraded_to_denied'.

    AGENT_ACTIVE_ROLE_LEVEL semantics (2026):
        read_only      - any verdict other than 'allowed' is downgraded to 'denied'.
                         Also, any write/mutating action is downgraded to 'denied'.
                         This is for sessions that may only observe, not act.
        supervised     - no change. Requires_approval stays requires_approval.
        unsupervised   - no change. Same as supervised (kept for explicitness).
    """
    role_policy = boundaries.get(role, {})
    if action in role_policy.get("denied", []):
        return ("denied", "none")
    if action in role_policy.get("requires_approval", []):
        decision = "requires_approval"
    elif action in role_policy.get("allowed", []):
        decision = "allowed"
    else:
        decision = "requires_approval"

    if role_level == "read_only":
        if decision != "allowed" or action not in READ_ONLY_ACTIONS:
            return ("denied", "downgraded_to_denied")
    return (decision, "none")


def emit_sarif(result: dict, decision: str) -> None:
    """Emit SARIF 2.1.0 output for GitHub Code Scanning integration."""
    level = "error" if decision == "denied" else "warning" if decision == "requires_approval" else "note"
    sarif_result = {
        "ruleId": "policy-check",
        "level": level,
        "message": {"text": result["message"]},
        "locations": [
            {
                "physicalLocation": {
                    "artifactLocation": {
                        "uri": "core/policies/action-boundaries.yaml",
                        "uriBaseId": "%SRCROOT%",
                    }
                }
            }
        ],
        "partialFingerprints": {
            "roleActionHash": f"{result['role']}:{result['mapped_action']}",
        },
    }
    sarif = {
        "$schema": "https://json.schemastore.org/sarif-2.1.0.json",
        "version": "2.1.0",
        "runs": [
            {
                "tool": {
                    "driver": {
                        "name": TOOL_NAME,
                        "version": TOOL_VERSION,
                        "rules": [
                            {
                                "id": "policy-check",
                                "name": "AgentPolicyCheck",
                                "shortDescription": {"text": "Agent role action boundary check"},
                            }
                        ],
                    }
                },
                "results": [sarif_result] if decision != "allowed" else [],
            }
        ],
    }
    print(json.dumps(sarif))


VALID_HOOK_PROFILES = {"minimal", "standard", "strict"}

PROTECTED_CONFIG_BASENAMES = {
    # ESLint
    ".eslintrc",
    ".eslintrc.js",
    ".eslintrc.cjs",
    ".eslintrc.json",
    ".eslintrc.yml",
    ".eslintrc.yaml",
    "eslint.config.js",
    "eslint.config.mjs",
    "eslint.config.cjs",
    "eslint.config.ts",
    "eslint.config.mts",
    "eslint.config.cts",
    # Prettier
    ".prettierrc",
    ".prettierrc.js",
    ".prettierrc.cjs",
    ".prettierrc.json",
    ".prettierrc.yml",
    ".prettierrc.yaml",
    "prettier.config.js",
    "prettier.config.cjs",
    "prettier.config.mjs",
    "prettier.config.ts",
    # Biome
    "biome.json",
    "biome.jsonc",
    ".biome.json",
    ".biome.jsonc",
    # Ruff
    ".ruff.toml",
    "ruff.toml",
    # ShellCheck
    ".shellcheckrc",
    # Stylelint
    ".stylelintrc",
    ".stylelintrc.json",
    ".stylelintrc.yml",
    ".stylelintrc.yaml",
    ".stylelintrc.js",
    ".stylelintrc.cjs",
    ".stylelintrc.mjs",
    "stylelint.config.js",
    "stylelint.config.cjs",
    "stylelint.config.mjs",
    "stylelint.config.ts",
    # Markdownlint
    ".markdownlint.json",
    ".markdownlint.jsonc",
    ".markdownlint.yaml",
    ".markdownlint.yml",
    ".markdownlint.cjs",
    ".markdownlint.mjs",
    ".markdownlintrc",
    ".markdownlint-cli2.jsonc",
    ".markdownlint-cli2.yaml",
    # Ignore files
    ".eslintignore",
    ".prettierignore",
    ".stylelintignore",
    ".markdownlintignore",
}

ADHOC_DOC_PATTERN = re.compile(
    r"^(NOTES|TODO|SCRATCH|TEMP|DRAFT|BRAINSTORM|SPIKE|DEBUG|WIP)\.(md|txt)$",
    re.IGNORECASE,
)
STRUCTURED_DOC_DIRS = (
    "docs/",
    ".claude/",
    "skills/",
    "core/",
    ".github/",
    "benchmarks/",
    "templates/",
    ".agent/",
    ".agents/",
)


def get_disabled_hooks() -> set[str]:
    raw = os.environ.get("AGENT_DISABLED_HOOKS", "")
    if not raw.strip():
        return set()
    disabled: set[str] = set()
    for item in raw.split(","):
        norm = item.strip().lower().replace("_", "-")
        if norm:
            disabled.add(norm)
    return disabled


def is_hook_disabled(hook_id: str, disabled_hooks: set[str]) -> bool:
    norm = hook_id.strip().lower().replace("_", "-")
    return norm in disabled_hooks or "all" in disabled_hooks


def is_lethal_operation(action: str, command: str) -> bool:
    """Check if action is a lethal operation (blocked under minimal profile)."""
    if action in {"force_push", "drop_database", "terminate_instance", "drop_storage_volume"}:
        return True
    cmd_lower = (command or "").lower()
    if "git push" in cmd_lower and any(
        p in cmd_lower for p in ("--force", " -f ", " -f\n", " -f\t", "origin -f", "origin --force")
    ):
        return True
    if any(p in cmd_lower for p in ("drop database", "drop table", "truncate table")):
        return True
    if any(p in cmd_lower for p in ("rm -rf /", "rm -rf /*", "rm -rf ~", "rm -rf ~/*", "rm -rf .", "rm -rf *")):
        return True
    if "migrate:fresh" in cmd_lower or "migrate:reset" in cmd_lower:
        return True
    return False


def _tokenize_shell_segment(segment: str) -> list[str]:
    """Tokenize a shell command segment, stripping surrounding quotes safely."""
    spaced = re.sub(r"(>>?)", r" \1 ", segment)
    try:
        return shlex.split(spaced)
    except Exception:
        return [tok.strip("\"'") for tok in spaced.split() if tok.strip("\"'")]


def check_config_protection(tool: str, command: str, file_path: str = "") -> str | None:
    """Return the name of the protected config file being modified, or None."""
    protected_lookup = {f.lower(): f for f in PROTECTED_CONFIG_BASENAMES}
    tool_lower = (tool or "").lower()

    if file_path and (
        tool_lower in MUTATING_TOOLS
        or tool_lower == "modify_file"
        or tool_lower.startswith("fs_write_")
    ):
        cand = Path(file_path.replace("\\", "/")).name.lower()
        if cand in protected_lookup:
            return protected_lookup[cand]

    if not command:
        return None

    mutating_cmds = {"rm", "del", "mv", "cp", "sed", "truncate", "unlink"}
    for segment in re.split(r"(?:&&|\|\||[;|])", command):
        tokens = _tokenize_shell_segment(segment)
        if not tokens:
            continue
        cmd_idx = 0
        while cmd_idx < len(tokens) and (
            "=" in tokens[cmd_idx]
            or Path(tokens[cmd_idx]).name.lower() in {"env", "sudo", "command"}
        ):
            cmd_idx += 1
        cmd_name = Path(tokens[cmd_idx]).name.lower() if cmd_idx < len(tokens) else ""

        # 1. Explicit output redirection targets (> file, >> file, >file)
        for idx, tok in enumerate(tokens):
            if tok in {">", ">>", "1>", "1>>"} and idx + 1 < len(tokens):
                target = Path(tokens[idx + 1]).name.lower()
                if target in protected_lookup:
                    return protected_lookup[target]
            elif tok.startswith((">", ">>")) and len(tok) > 1:
                target = Path(tok.lstrip(">")).name.lower()
                if target in protected_lookup:
                    return protected_lookup[target]

        # 2. tee writes directly to all non-flag file arguments
        if cmd_name == "tee":
            for tok in tokens[1:]:
                if not tok.startswith("-"):
                    target = Path(tok).name.lower()
                    if target in protected_lookup:
                        return protected_lookup[target]

        # 3. curl / wget explicit output flags
        if cmd_name in {"curl", "wget"}:
            expect_target = False
            for tok in tokens[1:]:
                if expect_target:
                    target = Path(tok).name.lower()
                    if target in protected_lookup:
                        return protected_lookup[target]
                    expect_target = False
                    continue
                if tok in {"-o", "-O", "--output", "--output-document"}:
                    expect_target = True
                elif tok.startswith(("--output=", "--output-document=")):
                    target = Path(tok.split("=", 1)[1]).name.lower()
                    if target in protected_lookup:
                        return protected_lookup[target]

        # 4. File-mutating commands referencing a protected config
        if cmd_name in mutating_cmds:
            for tok in tokens[1:]:
                target = Path(tok).name.lower()
                if target in protected_lookup:
                    return protected_lookup[target]

    return None


def check_git_hook_bypass(command: str) -> bool:
    """Return True if command attempts to bypass git hooks (including clustered short flags)."""
    if not command:
        return False
    cmd_lower = command.lower()
    if "--no-verify" in cmd_lower or "--hooks-path" in cmd_lower or "core.hookspath" in cmd_lower:
        return True

    # Tokenized inspection to recognize clustered short flags (-anm, -snm, -vnm)
    # and avoid false positives on flags inside commit messages (-m "fix -n bug")
    try:
        tokens = shlex.split(command)
    except Exception:
        tokens = command.split()

    git_idx = None
    for i, tok in enumerate(tokens):
        if tok.lower() == "git":
            git_idx = i
            break

    if git_idx is not None:
        commit_found = False
        commit_args: list[str] = []
        for i in range(git_idx + 1, len(tokens)):
            if not commit_found:
                if tokens[i].lower() == "commit":
                    commit_found = True
            else:
                commit_args.append(tokens[i])

        if commit_found:
            skip_next = False
            for arg in commit_args:
                if skip_next:
                    skip_next = False
                    continue
                if arg == "--":
                    break
                if arg == "--no-verify":
                    return True
                if arg in ("-m", "-F", "-c", "-C", "--message", "--file", "-u", "-t", "--template", "--author"):
                    skip_next = True
                    continue
                if arg.startswith("-m"):
                    continue
                if arg.startswith("-") and not arg.startswith("--"):
                    if "n" in arg[1:]:
                        return True
            return False

    # Regex fallback for complex shell pipelines/subshells (e.g. git commit -anm)
    if re.search(r"\bgit\b.*?\bcommit\b.*(?:\s|^)-[a-zA-Z0-9]*n[a-zA-Z0-9]*(?:\s|$)", cmd_lower):
        return True

    return False


def check_doc_warning(file_path: str, command: str) -> str | None:
    candidate = file_path
    if not candidate and command:
        for token in command.split():
            if re.search(r"\.(md|txt)$", token, re.IGNORECASE):
                candidate = token
                break
    if not candidate:
        return None
    normalized = candidate.replace("\\", "/")
    basename = Path(normalized).name
    if ADHOC_DOC_PATTERN.match(basename):
        if not any(s_dir in normalized for s_dir in STRUCTURED_DOC_DIRS):
            return (
                f"Ad-hoc documentation file detected: '{candidate}'. "
                "Use structured directory (e.g. docs/, core/skills/)."
            )
    return None


def check_git_clean() -> bool:
    """Return True if git working tree is clean, False otherwise (fail-closed)."""
    try:
        proc = subprocess.run(
            ["git", "status", "--porcelain"],
            capture_output=True,
            text=True,
            check=False,
            timeout=5,
        )
        return proc.returncode == 0 and len(proc.stdout.strip()) == 0
    except Exception:
        return False


def resolve_rule_id(role: str, action: str, level_modifier: str, rule_override: str = "") -> str:
    """Determine the policy rule_id for OCSF metadata."""
    if rule_override:
        return rule_override
    env_rule = os.environ.get("AGENT_POLICY_RULE_ID")
    if env_rule:
        return env_rule
    if level_modifier == "downgraded_to_denied":
        return "policy.level.read_only_downgrade"
    if action == "bypass_ai_guardrail":
        return "compliance.safety.always_denied"
    return f"policy.action_boundary.{action}"


def emit_audit_event(
    result: dict,
    decision: str,
    level_modifier: str,
    audit_path: Path,
    rule_override: str = "",
) -> None:
    """Write a single OCSF Class UID 99001 audit event to the configured path.

    Best-effort: failures are reported to stderr with 'WARN:' but do not change
    the exit code, preserving policy decision as the primary signal.
    """
    try:
        audit_path.parent.mkdir(parents=True, exist_ok=True)
        import hashlib
        import hmac
        import time

        role = result.get("role", "agent-coordinator")
        actor_name = os.environ.get("AGENT_ACTOR_NAME") or role
        actor_uid = (
            os.environ.get("AGENT_SVID_UID")
            or os.environ.get("AGENT_SVID_TOKEN_ID")
            or os.environ.get("AGENT_ACTOR_UID")
            or f"spiffe://agent-skills/role/{role}"
        )
        mapped_action = result.get("mapped_action", "")
        cmd_hash = hashlib.sha256((result.get("command") or "").encode("utf-8")).hexdigest()[:16]
        severity_id = 1 if decision == "allowed" else 3 if decision == "requires_approval" else 4
        status_code = (
            "ALLOWED" if decision == "allowed"
            else "HITL_TRIGGERED" if decision == "requires_approval"
            else "POLICY_DENIED"
        )
        rule_id = resolve_rule_id(role, mapped_action, level_modifier, rule_override)

        event = {
            "class_uid": 99001,
            "category_uid": 9,
            "activity_id": 1,
            "time": int(time.time()),
            "severity_id": severity_id,
            "actor": {
                "user": {
                    "name": actor_name,
                    "type": "Non-Human Identity",
                    "uid": actor_uid,
                }
            },
            "action": {
                "name": mapped_action,
                "command_sha256_16": cmd_hash,
            },
            "status": decision,
            "status_code": status_code,
            "message": result.get("message", ""),
            "metadata": {
                "policy_version": "2.0.0",
                "rule_id": rule_id,
            },
            "resource": {
                "type": "tool",
                "name": result.get("tool", ""),
            },
            "decision": decision,
            "level_modifier": level_modifier,
        }

        if result.get("trace_id"):
            event["trace"] = {"id": result["trace_id"]}

        signing_key = os.environ.get("AGENT_SIGNING_KEY", "").strip()
        if signing_key:
            prev_hmac = "0" * 64
            if audit_path.is_file():
                existing_lines = [
                    ln.strip()
                    for ln in audit_path.read_text(encoding="utf-8", errors="replace").splitlines()
                    if ln.strip()
                ]
                if existing_lines:
                    try:
                        last_obj = json.loads(existing_lines[-1])
                        if isinstance(last_obj, dict) and isinstance(last_obj.get("hmac"), str) and last_obj["hmac"]:
                            prev_hmac = last_obj["hmac"]
                    except json.JSONDecodeError:
                        pass
            event["prev_hmac"] = prev_hmac
            event["hmac_alg"] = "HMAC-SHA256"
            canonical = json.dumps(
                event,
                sort_keys=True,
                separators=(",", ":"),
                ensure_ascii=False,
            ).encode("utf-8")
            event["hmac"] = hmac.new(signing_key.encode("utf-8"), canonical, hashlib.sha256).hexdigest()

        with open(audit_path, "a", encoding="utf-8") as f:
            f.write(json.dumps(event, ensure_ascii=False) + "\n")
    except Exception as exc:
        print(f"WARN: failed to write audit event: {exc}", file=sys.stderr)


MODEL_PRICING: dict[str, dict[str, float]] = {
    "claude-3-7-sonnet": {"input": 3.0, "output": 15.0, "cache_read": 0.30, "reasoning": 15.0},
    "claude-3-5-sonnet": {"input": 3.0, "output": 15.0, "cache_read": 0.30, "reasoning": 15.0},
    "claude-3-5-haiku": {"input": 0.80, "output": 4.0, "cache_read": 0.08, "reasoning": 4.0},
    "gpt-4o": {"input": 2.50, "output": 10.0, "cache_read": 1.25, "reasoning": 10.0},
    "gpt-4o-mini": {"input": 0.15, "output": 0.60, "cache_read": 0.075, "reasoning": 0.60},
    "deepseek-r1": {"input": 0.55, "output": 2.19, "cache_read": 0.14, "reasoning": 2.19},
    "deepseek-v3": {"input": 0.27, "output": 1.10, "cache_read": 0.07, "reasoning": 1.10},
    "gemini-2.0-flash": {"input": 0.10, "output": 0.40, "cache_read": 0.025, "reasoning": 0.40},
}

MUTATING_ACTIONS = {"write_file", "create_file", "delete_file", "modify_environment_config"}
MUTATING_TOOLS = {
    "write",
    "write_file",
    "edit",
    "edit_file",
    "multiedit",
    "create_file",
    "delete_file",
    "move_file",
    "replace_file_content",
    "multi_replace_file_content",
    "write_to_file",
}
LIFECYCLE_OPS = {"sessionstart", "sessionend", "stop", "invoke_agent", "invoke_workflow", "plan"}
VERIFY_CMD_RE = re.compile(
    r"\b(pytest|unittest|validate-all\.py|validate-policies(?:\.py)?|npm\s+test|node\s+--test|"
    r"go\s+test|go\s+build|cargo\s+test|cargo\s+check|vitest|jest|hugo|eslint|ruff|mypy|black|flake8|tsc)\b",
    re.IGNORECASE,
)

_TASK_CONTRACT_MOD: Any = None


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
                    import time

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


def _safe_int(val: Any, default: int = 0) -> int:
    try:
        if val is None or val == "":
            return default
        return int(val)
    except (TypeError, ValueError):
        return default


def _calculate_cost_usd(
    model: str,
    input_tokens: int = 0,
    output_tokens: int = 0,
    cache_read_tokens: int = 0,
    reasoning_tokens: int = 0,
) -> float:
    pricing = MODEL_PRICING.get((model or "").lower()) or MODEL_PRICING["claude-3-5-haiku"]
    input_cost = (input_tokens / 1_000_000) * pricing["input"]
    output_cost = (output_tokens / 1_000_000) * pricing["output"]
    cache_cost = (cache_read_tokens / 1_000_000) * pricing.get("cache_read", 0.0)
    reasoning_cost = (reasoning_tokens / 1_000_000) * pricing.get("reasoning", pricing["output"])
    return round(input_cost + output_cost + cache_cost + reasoning_cost, 6)


def _resolve_spans_file(trace_id: str, repo_root: Path, root: Path) -> Path | None:
    if not trace_id.strip():
        return None
    norm = trace_id.strip().replace("-", "")[:32].ljust(32, "0")
    for env_key in ("AGENT_SPANS_DIR", "AGENT_TRACE_SPANS_DIR"):
        env_dir = os.environ.get(env_key, "").strip()
        if env_dir:
            return Path(env_dir) / f"{norm}.jsonl"
    repo_cand = repo_root / "core" / "observability" / "spans" / f"{norm}.jsonl"
    if repo_cand.is_file():
        return repo_cand
    return root / "core" / "observability" / "spans" / f"{norm}.jsonl"


def _load_spans(span_file: Path | None) -> list[dict[str, Any]]:
    if span_file is None or not span_file.is_file():
        return []
    out: list[dict[str, Any]] = []
    for line in span_file.read_text(encoding="utf-8", errors="replace").splitlines():
        s = line.strip()
        if not s:
            continue
        try:
            obj = json.loads(s)
            if isinstance(obj, dict):
                out.append(obj)
        except json.JSONDecodeError:
            continue
    return out


def _compute_trace_metrics(spans: list[dict[str, Any]]) -> dict[str, Any]:
    tool_calls = 0
    consecutive_failures = 0
    missing_progress_steps = 0
    total_tokens = 0
    total_cost_usd = 0.0

    for span in spans:
        attrs = span.get("attributes") if isinstance(span.get("attributes"), dict) else {}
        hook = str(attrs.get("hook") or "").strip().lower()
        op = str(span.get("operation") or "").strip().lower()
        tool_name = str(attrs.get("tool_name") or op).strip().lower()
        status = str(span.get("status") or "").strip().lower()
        exit_code = _safe_int(attrs.get("exit_code") if "exit_code" in attrs else span.get("exit_code"), 0)

        inp = _safe_int(attrs.get("input_tokens") if "input_tokens" in attrs else attrs.get("gen_ai.usage.input_tokens"))
        out = _safe_int(attrs.get("output_tokens") if "output_tokens" in attrs else attrs.get("gen_ai.usage.output_tokens"))
        reason_tok = _safe_int(
            attrs.get("reasoning_tokens")
            if "reasoning_tokens" in attrs
            else attrs.get("gen_ai.usage.reasoning.output_tokens")
        )
        cache_read = _safe_int(
            attrs.get("cache_read_tokens")
            if "cache_read_tokens" in attrs
            else attrs.get("gen_ai.usage.cache_read.input_tokens")
        )
        tok = _safe_int(attrs.get("total_tokens") if "total_tokens" in attrs else attrs.get("gen_ai.usage.total_tokens"))
        total_tokens += tok if tok > 0 else (inp + out + reason_tok)

        raw_cost = attrs.get("cost_usd")
        if raw_cost is None:
            raw_cost = attrs.get("gen_ai.usage.cost_usd")
        if raw_cost is None:
            raw_cost = span.get("cost_usd")
        if raw_cost is not None:
            try:
                total_cost_usd += float(raw_cost)
            except (TypeError, ValueError):
                pass
        elif inp or out or reason_tok or cache_read:
            model = str(attrs.get("model") or attrs.get("gen_ai.request.model") or "")
            total_cost_usd += _calculate_cost_usd(model, inp, out, cache_read, reason_tok)

        is_lifecycle = hook in {"sessionstart", "sessionend", "stop"} or op in LIFECYCLE_OPS
        if is_lifecycle:
            continue

        tool_calls += 1
        is_error = status == "error" or exit_code != 0
        if is_error:
            consecutive_failures += 1
        else:
            consecutive_failures = 0

        cmd = str(attrs.get("command") or attrs.get("tool.command") or span.get("command") or "")
        is_mutating_ok = status == "ok" and (hook == "afterfileedit" or tool_name in MUTATING_TOOLS or op in MUTATING_TOOLS)
        is_verify_ok = status == "ok" and exit_code == 0 and bool(VERIFY_CMD_RE.search(cmd))
        has_artifact = status == "ok" and (bool(attrs.get("emitted_artifact")) or attrs.get("progress") is True)
        if is_mutating_ok or is_verify_ok or has_artifact:
            missing_progress_steps = 0
        else:
            missing_progress_steps += 1

    return {
        "tool_calls": tool_calls,
        "consecutive_failures": consecutive_failures,
        "missing_progress_steps": missing_progress_steps,
        "total_tokens": total_tokens,
        "total_cost_usd": round(total_cost_usd, 6),
    }


def _resolve_budgets(contract: dict[str, Any] | None) -> tuple[dict[str, Any], bool]:
    budgets: dict[str, Any] = dict(contract.get("budgets") or {}) if contract else {}
    has_env_override = False
    int_env_map = {
        "AGENT_MAX_TOOL_CALLS": "max_tool_calls",
        "AGENT_MAX_CONSECUTIVE_FAILURES": "max_consecutive_failures",
        "AGENT_MAX_MISSING_PROGRESS_STEPS": "max_missing_progress_steps",
        "AGENT_MAX_TOKENS": "max_tokens",
    }
    for env_key, b_key in int_env_map.items():
        raw = os.environ.get(env_key, "").strip()
        if raw:
            try:
                budgets[b_key] = int(raw)
                has_env_override = True
            except ValueError:
                pass
    raw_cost = os.environ.get("AGENT_MAX_COST_USD", "").strip()
    if raw_cost:
        try:
            budgets["max_cost_usd"] = float(raw_cost)
            has_env_override = True
        except ValueError:
            pass
    raw_hitl = os.environ.get("AGENT_HITL_ON_BUDGET_WARNING", "").strip().lower()
    if raw_hitl in {"true", "1", "yes"}:
        budgets["hitl_on_budget_warning"] = True
    elif raw_hitl in {"false", "0", "no"}:
        budgets["hitl_on_budget_warning"] = False
    return budgets, has_env_override


def _evaluate_spend_and_circuit_breaker(
    metrics: dict[str, Any],
    budgets: dict[str, Any],
    disabled_hooks: set[str],
) -> tuple[str | None, str, str]:
    hitl = bool(budgets.get("hitl_on_budget_warning", True))

    if not is_hook_disabled("spend-rails", disabled_hooks):
        max_calls = budgets.get("max_tool_calls")
        if max_calls is not None and metrics["tool_calls"] >= max_calls:
            return (
                "denied",
                "budget.max_tool_calls_exceeded",
                f"POLICY DENIED: Tool call budget exceeded ({metrics['tool_calls']}/{max_calls}).",
            )
        max_tokens = budgets.get("max_tokens")
        if max_tokens is not None and metrics["total_tokens"] >= max_tokens:
            return (
                "denied",
                "budget.max_tokens_exceeded",
                f"POLICY DENIED: Token budget exceeded ({metrics['total_tokens']}/{max_tokens}).",
            )
        max_cost = budgets.get("max_cost_usd")
        if max_cost is not None and (
            (max_cost > 0 and metrics["total_cost_usd"] >= max_cost)
            or (max_cost == 0 and metrics["total_cost_usd"] > 0)
        ):
            return (
                "denied",
                "budget.max_cost_usd_exceeded",
                f"POLICY DENIED: USD spend ceiling exceeded (${metrics['total_cost_usd']:.4f}/${max_cost:.4f}).",
            )

    if not is_hook_disabled("circuit-breaker", disabled_hooks):
        max_fail = budgets.get("max_consecutive_failures")
        if max_fail is not None and metrics["consecutive_failures"] >= max_fail:
            verdict = "requires_approval" if hitl else "denied"
            return (
                verdict,
                "circuit_breaker.consecutive_failures_tripped",
                f"CIRCUIT BREAKER: {metrics['consecutive_failures']} consecutive tool failures (limit={max_fail}).",
            )
        max_noprog = budgets.get("max_missing_progress_steps")
        if max_noprog is not None and metrics["missing_progress_steps"] >= max_noprog:
            verdict = "requires_approval" if hitl else "denied"
            return (
                verdict,
                "circuit_breaker.missing_progress_tripped",
                f"CIRCUIT BREAKER: {metrics['missing_progress_steps']} consecutive steps without progress (limit={max_noprog}).",
            )

    if hitl and not is_hook_disabled("spend-rails", disabled_hooks):
        max_calls = budgets.get("max_tool_calls")
        if max_calls is not None and max_calls > 0 and metrics["tool_calls"] >= 0.8 * max_calls:
            return (
                "requires_approval",
                "budget.warning_threshold",
                f"BUDGET WARNING: Tool calls at >=80% ceiling ({metrics['tool_calls']}/{max_calls}).",
            )
        max_tokens = budgets.get("max_tokens")
        if max_tokens is not None and max_tokens > 0 and metrics["total_tokens"] >= 0.8 * max_tokens:
            return (
                "requires_approval",
                "budget.warning_threshold",
                f"BUDGET WARNING: Token usage at >=80% ceiling ({metrics['total_tokens']}/{max_tokens}).",
            )
        max_cost = budgets.get("max_cost_usd")
        if max_cost is not None and max_cost > 0 and metrics["total_cost_usd"] >= 0.8 * max_cost:
            return (
                "requires_approval",
                "budget.warning_threshold",
                f"BUDGET WARNING: Cost at >=80% ceiling (${metrics['total_cost_usd']:.4f}/${max_cost:.4f}).",
            )

    return None, "", ""


def run_self_test() -> int:
    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp)
        contract_path = root / "task-contract.json"
        spans_dir = root / "spans"
        spans_dir.mkdir(parents=True, exist_ok=True)
        trace_id = "b" * 32

        contract = {
            "schema_version": "1.0",
            "task_id": "policy-selftest",
            "goal": "Self-test check-policy gates",
            "owns": ["src/**"],
            "forbidden_paths": ["src/secrets/**"],
            "required_checks": ["pytest"],
            "acceptance_criteria": ["tests pass"],
            "budgets": {
                "max_tool_calls": 5,
                "max_consecutive_failures": 2,
                "max_missing_progress_steps": 3,
                "max_tokens": 1000,
                "max_cost_usd": 1.0,
                "hitl_on_budget_warning": True,
            },
            "trace_id": trace_id,
        }
        contract_path.write_text(json.dumps(contract), encoding="utf-8")

        base_env = os.environ.copy()
        base_env.update({
            "AGENT_ACTIVE_ROLE": "backend-developer",
            "AGENT_HOOK_PROFILE": "standard",
            "AGENT_DISABLED_HOOKS": "",
            "AGENT_SPANS_DIR": str(spans_dir),
            "AGENT_TRACE_ID": trace_id,
        })
        script = str(Path(__file__).resolve())

        def _run_hook(env_map: dict[str, str]) -> subprocess.CompletedProcess[str]:
            return subprocess.run(
                [sys.executable, script, "--format", "json", "--repo-root", str(root)],
                env=env_map,
                stdin=subprocess.DEVNULL,
                capture_output=True,
                text=True,
                check=False,
                timeout=15,
            )

        # 1. Pass-through without contract
        p_pass = _run_hook({**base_env, "CURSOR_TOOL_NAME": "edit_file", "CURSOR_FILE_PATH": "README.md", "AGENT_TASK_CONTRACT_PATH": ""})
        assert p_pass.returncode == 0, p_pass.stdout + p_pass.stderr

        # 2. With contract: in-scope allowed, out-of-scope denied, forbidden denied, read_file allowed
        c_env = {**base_env, "AGENT_TASK_CONTRACT_PATH": str(contract_path)}
        p_in = _run_hook({**c_env, "CURSOR_TOOL_NAME": "edit_file", "CURSOR_FILE_PATH": "src/app.py"})
        assert p_in.returncode == 0, p_in.stdout

        p_out = _run_hook({**c_env, "CURSOR_TOOL_NAME": "edit_file", "CURSOR_FILE_PATH": "README.md"})
        assert p_out.returncode == 1, p_out.stdout

        p_forb = _run_hook({**c_env, "CURSOR_TOOL_NAME": "edit_file", "CURSOR_FILE_PATH": "src/secrets/key.pem"})
        assert p_forb.returncode == 1, p_forb.stdout

        p_read = _run_hook({**c_env, "CURSOR_TOOL_NAME": "read_file", "CURSOR_FILE_PATH": "README.md"})
        assert p_read.returncode == 0, p_read.stdout

        # 3. 80% cost warning -> exit 2
        span_file = spans_dir / f"{trace_id}.jsonl"
        span_file.write_text(
            json.dumps({
                "trace_id": trace_id,
                "span_id": "1" * 16,
                "role": "backend-developer",
                "operation": "edit_file",
                "status": "ok",
                "attributes": {"hook": "afterFileEdit", "tool_name": "edit_file", "total_tokens": 100, "cost_usd": 0.85},
            }) + "\n",
            encoding="utf-8",
        )
        p_warn = _run_hook({**c_env, "CURSOR_TOOL_NAME": "edit_file", "CURSOR_FILE_PATH": "src/app.py"})
        assert p_warn.returncode == 2, p_warn.stdout

        # 4. Consecutive failure circuit breaker -> exit 2
        span_file.write_text(
            "\n".join([
                json.dumps({"trace_id": trace_id, "span_id": "2" * 16, "role": "backend-developer", "operation": "run_terminal_cmd", "status": "error", "attributes": {"exit_code": 1}}),
                json.dumps({"trace_id": trace_id, "span_id": "3" * 16, "role": "backend-developer", "operation": "run_terminal_cmd", "status": "error", "attributes": {"exit_code": 1}}),
            ]) + "\n",
            encoding="utf-8",
        )
        p_cb = _run_hook({**c_env, "CURSOR_TOOL_NAME": "edit_file", "CURSOR_FILE_PATH": "src/app.py"})
        assert p_cb.returncode == 2, p_cb.stdout

        # 5. Hard max_tool_calls ceiling -> exit 1
        span_file.write_text(
            "\n".join(
                json.dumps({"trace_id": trace_id, "span_id": f"{i:016x}", "role": "backend-developer", "operation": "edit_file", "status": "ok", "attributes": {"hook": "afterFileEdit"}})
                for i in range(5)
            ) + "\n",
            encoding="utf-8",
        )
        p_max = _run_hook({**c_env, "CURSOR_TOOL_NAME": "edit_file", "CURSOR_FILE_PATH": "src/app.py"})
        assert p_max.returncode == 1, p_max.stdout

    print("check-policy self-test PASSED.")
    return 0


def main() -> int:
    default_audit_path = pack_root() / ".agent" / "audit" / "policy-events.jsonl"
    env_audit_path = os.environ.get("AGENT_AUDIT_LOG_PATH", "").strip()
    if env_audit_path:
        default_audit_path = Path(env_audit_path)

    parser = argparse.ArgumentParser(
        description="Check agent tool action against action-boundaries.yaml."
    )
    parser.add_argument(
        "--format",
        choices=["text", "json", "sarif"],
        default="json",
        help="Output format (default: json). Use 'sarif' for GitHub Code Scanning.",
    )
    parser.add_argument(
        "--profile",
        choices=["minimal", "standard", "strict"],
        default=None,
        help="Hook execution profile: minimal (lethal only), standard (default), strict (with clean & doc checks).",
    )
    parser.add_argument(
        "--emit-audit",
        action="store_true",
        help="Append a policy_decision audit event in OCSF 99001 format to the audit path.",
    )
    parser.add_argument(
        "--audit-path",
        type=Path,
        default=default_audit_path,
        help="Path for --emit-audit (default: .agent/audit/policy-events.jsonl in pack root).",
    )
    parser.add_argument(
        "--contract",
        type=Path,
        default=None,
        help="Optional explicit path to TaskContract JSON.",
    )
    parser.add_argument(
        "--repo-root",
        type=Path,
        default=None,
        help="Repository root for resolving relative TaskContract paths.",
    )
    parser.add_argument(
        "--self-test",
        action="store_true",
        help="Run isolated self-test in a temporary directory.",
    )
    args = parser.parse_args()
    if args.self_test:
        return run_self_test()

    stdin_payload = _read_stdin_payload()
    stdin_tool_input = stdin_payload.get("tool_input") if isinstance(stdin_payload.get("tool_input"), dict) else {}

    raw_role = os.environ.get("AGENT_ACTIVE_ROLE")
    role = raw_role.strip() if raw_role else "agent-coordinator"
    if not role:
        role = "agent-coordinator"

    role_level = os.environ.get("AGENT_ACTIVE_ROLE_LEVEL", "supervised").strip().lower()
    if role_level not in {"read_only", "supervised", "unsupervised"}:
        role_level = "supervised"

    env_profile = os.environ.get("AGENT_HOOK_PROFILE", "").strip().lower()
    profile = args.profile or (env_profile if env_profile in VALID_HOOK_PROFILES else "standard")

    disabled_hooks = get_disabled_hooks()

    tool = (
        (os.environ.get("CURSOR_TOOL_NAME") or "").strip()
        or (os.environ.get("TOOL_NAME") or "").strip()
        or str(stdin_payload.get("tool_name") or "").strip()
        or "write"
    )

    command = (
        (os.environ.get("CURSOR_COMMAND") or "").strip()
        or (os.environ.get("TOOL_COMMAND") or "").strip()
        or str(stdin_tool_input.get("command") or "").strip()
    )
    trace_id = (
        (os.environ.get("AGENT_TRACE_ID") or "").strip()
        or str(stdin_payload.get("trace_id") or "").strip()
    )
    file_path = (
        (os.environ.get("CURSOR_FILE_PATH") or "").strip()
        or (os.environ.get("FILE_PATH") or "").strip()
        or (os.environ.get("TARGET_FILE") or "").strip()
        or str(stdin_tool_input.get("file_path") or stdin_tool_input.get("path") or "").strip()
    )

    root = pack_root()
    boundaries_path = root / "core" / "policies" / "action-boundaries.yaml"
    tc_mod = _load_task_contract_mod()
    repo_root = tc_mod._resolve_clean_path(args.repo_root or Path.cwd())
    explicit_contract = (args.contract is not None) or bool(os.environ.get("AGENT_TASK_CONTRACT_PATH", "").strip())
    contract_path = tc_mod.resolve_contract_path(args.contract, repo_root)
    has_contract = explicit_contract or contract_path.is_file()
    _, has_budget_env = _resolve_budgets(None)
    has_boundaries = boundaries_path.is_file()
    if not has_boundaries and not has_contract and not has_budget_env:
        print("policy check skipped: no boundaries file", file=sys.stderr)
        return 0

    if has_boundaries:
        try:
            boundaries = load_boundaries(root)
            mcp_map = load_mcp_tool_map(root)
            known = set()
            for prof in boundaries.values():
                if isinstance(prof, dict):
                    for t in ("allowed", "requires_approval", "denied"):
                        known.update(prof.get(t) or [])
            mcp_map["known_actions"] = known
        except Exception as exc:  # noqa: BLE001
            print(f"ERROR loading policy files: {exc}", file=sys.stderr)
            return 2
    else:
        boundaries = {}
        try:
            mcp_map = load_mcp_tool_map(root)
        except Exception:
            mcp_map = {}
        mcp_map.setdefault("known_actions", set())

    if role not in boundaries and role.lower() in boundaries:
        role = role.lower()

    action = map_tool_to_action(tool, command, mcp_map, disabled_hooks)
    warnings: list[str] = []
    rule_override = ""
    owns_check: dict[str, Any] | None = None
    budget_status: dict[str, Any] | None = None

    # Check if policy checking as a whole is disabled
    if (
        is_hook_disabled("policy-check", disabled_hooks)
        or is_hook_disabled("check-policy", disabled_hooks)
        or is_hook_disabled("action-boundaries", disabled_hooks)
    ):
        decision = "allowed"
        level_modifier = "none"
        message = f"Action '{action}' allowed (policy-check bypassed via AGENT_DISABLED_HOOKS)"
    else:
        if profile == "minimal":
            # Minimal profile: block lethal operations only for baseline role boundaries
            if not is_hook_disabled("lethal-operations", disabled_hooks) and is_lethal_operation(action, command):
                decision = "denied"
                level_modifier = "none"
                message = f"POLICY DENIED: Lethal operation '{action}' blocked by minimal policy profile"
                rule_override = "compliance.safety.lethal_operation_denied"
            else:
                decision = "allowed"
                level_modifier = "none"
                message = f"Action '{action}' allowed by minimal policy profile"
        else:
            # Standard and Strict profiles
            bypass_detected = False
            if not is_hook_disabled("block-no-verify", disabled_hooks) and not is_hook_disabled("no-verify", disabled_hooks):
                if check_git_hook_bypass(command):
                    bypass_detected = True
                    decision = "denied"
                    level_modifier = "none"
                    action = "bypass_ai_guardrail"
                    message = "POLICY DENIED: Git hook bypass flag detected (--no-verify / core.hooksPath). AI agents must not bypass verification hooks."
                    rule_override = "compliance.safety.always_denied"

            config_violation = None
            if not bypass_detected and not is_hook_disabled("config-protection", disabled_hooks):
                config_violation = check_config_protection(tool, command, file_path)
                if config_violation:
                    decision = "denied"
                    level_modifier = "none"
                    action = "modify_environment_config"
                    message = f"POLICY DENIED: Modification of protected linter/formatter config file '{config_violation}' is blocked by config-protection policy. Fix the code instead."
                    rule_override = "policy.config_protection.denied"

            if not bypass_detected and not config_violation:
                if has_boundaries:
                    decision, level_modifier = check_action(role, action, boundaries, role_level)
                    message = f"Action '{action}' for role '{role}' (level={role_level}): {decision}"
                else:
                    decision, level_modifier = "allowed", "none"
                    message = f"Action '{action}' allowed (role boundaries skipped: no boundaries file)"

            # Strict profile additional checks
            if profile == "strict":
                if not is_hook_disabled("doc-warnings", disabled_hooks) and not is_hook_disabled("doc-warning", disabled_hooks):
                    doc_warn = check_doc_warning(file_path, command)
                    if doc_warn:
                        warnings.append(doc_warn)

                if not is_hook_disabled("git-status-clean", disabled_hooks) and not is_hook_disabled("git-clean", disabled_hooks):
                    if action in {"git_push", "push_to_production", "run_deployment"}:
                        if not check_git_clean():
                            decision = "denied"
                            level_modifier = "none"
                            message = "POLICY DENIED: Working tree has uncommitted changes in strict profile. Commit or stash changes before deployment/push."
                            rule_override = "policy.strict.git_dirty"

        # TaskContract owns & active-trace spend/circuit-breaker gates (active across all profiles)
        tc_mod = _load_task_contract_mod()
        explicit_contract = (args.contract is not None) or bool(os.environ.get("AGENT_TASK_CONTRACT_PATH", "").strip())
        contract_path = tc_mod.resolve_contract_path(args.contract, repo_root)
        contract: dict[str, Any] | None = None
        contract_error = ""

        if not is_hook_disabled("task-contract", disabled_hooks) and (explicit_contract or contract_path.is_file()):
            try:
                contract = tc_mod.load_contract(contract_path, validate=True)
            except Exception as exc:
                contract_error = str(exc)

        if contract_error and decision != "denied":
            decision = "denied"
            level_modifier = "none"
            message = f"POLICY DENIED: Invalid TaskContract ({contract_path}): {contract_error}"
            rule_override = "task_contract.invalid_contract"

        budgets, has_budget_env = _resolve_budgets(contract)
        if not trace_id and contract and contract.get("trace_id"):
            trace_id = str(contract["trace_id"])

        if decision != "denied" and (contract is not None or has_budget_env):
            is_mutating = (
                action in MUTATING_ACTIONS
                or tool.lower() in MUTATING_TOOLS
                or tool.lower().startswith("fs_write_")
            )
            if (
                contract is not None
                and file_path
                and is_mutating
                and not is_hook_disabled("task-contract", disabled_hooks)
            ):
                owns_check = tc_mod.check_path_ownership(contract, file_path, repo_root=repo_root)
                if not owns_check["allowed"]:
                    decision = "denied"
                    level_modifier = "none"
                    message = f"POLICY DENIED: {owns_check['reason']}"
                    rule_override = f"task_contract.{owns_check['violation']}"

            if decision != "denied" and budgets:
                span_file = _resolve_spans_file(trace_id, repo_root, root)
                spans = _load_spans(span_file)
                metrics = _compute_trace_metrics(spans)
                budget_status = {"metrics": metrics, "budgets": budgets}
                gate_verdict, gate_rule, gate_msg = _evaluate_spend_and_circuit_breaker(
                    metrics, budgets, disabled_hooks
                )
                if gate_verdict == "denied":
                    decision = "denied"
                    level_modifier = "none"
                    message = gate_msg
                    rule_override = gate_rule
                elif gate_verdict == "requires_approval":
                    decision = "requires_approval"
                    message = gate_msg
                    rule_override = gate_rule

        if role_level == "read_only" and decision == "requires_approval":
            decision = "denied"
            level_modifier = "downgraded_to_denied"

    result = {
        "advisory": False,
        "profile": profile,
        "role": role,
        "role_level": role_level,
        "tool": tool,
        "command": command[:120] if command else "",
        "mapped_action": action,
        "decision": decision,
        "level_modifier": level_modifier,
        "message": message,
        **({"disabled_hooks": sorted(list(disabled_hooks))} if disabled_hooks else {}),
        **({"warnings": warnings} if warnings else {}),
        **({"trace_id": trace_id} if trace_id else {}),
        **({"owns_check": owns_check} if owns_check is not None else {}),
        **({"budget_status": budget_status} if budget_status is not None else {}),
    }

    if args.emit_audit:
        emit_audit_event(result, decision, level_modifier, args.audit_path, rule_override)

    if args.format == "json":
        print(json.dumps(result))
    elif args.format == "sarif":
        emit_sarif(result, decision)
    else:
        print(result["message"])

    if decision == "denied":
        if args.format == "text":
            print(f"POLICY DENIED: role '{role}' cannot perform '{action}'", file=sys.stderr)
        return 1

    if decision == "requires_approval":
        if args.format == "text":
            print(
                f"POLICY APPROVAL REQUIRED: role '{role}' needs approval for '{action}'",
                file=sys.stderr,
            )
        return 2

    return 0


if __name__ == "__main__":
    sys.exit(main())
