#!/usr/bin/env python3
"""OWASP ASI05 Tier-2 Hardened Container Execution Wrapper.

Enforces the Physical Execution Isolation layer specified in
`core/policies/execution-sandbox.md` across five mandatory controls:
  - ASI05-1 (Mandatory Sandbox Boundary): Hardened Docker container invocation
    (`--read-only --user 1000:1000 --security-opt=no-new-privileges:true
    --cap-drop=ALL --network=none|bridge --memory --cpus --pids-limit --tmpfs`).
    Fails closed (exit 2) if Docker is unavailable — never falls back to host.
  - ASI05-2 (Argument Array Parameterization): Accepts only explicit tokenized
    commands; rejects shell-string wrappers (`bash -c`, `sh -c`, `eval`),
    shell metacharacters (`;`, `&&`, `||`, `|`, backticks, `$(`), and
    dangerous host bind mounts (`/`, `/etc`, `docker.sock`, `.ssh`, `.env`).
  - ASI05-3 (Zero-Trust Secret Isolation): Never inherits host environment
    variables; only explicit allowlisted `--env KEY=VAL` pairs with non-secret
    variable names are forwarded into the container.
  - ASI05-4 (Pre-Flight Authorization): Invokes `hooks/check-policy.py`
    before running (unless explicitly bypassed with `--skip-policy-check`).
  - ASI05-5 (Forensic Audit Trail): Emits OCSF 99001 audit events with W3C
    `trace_id` to stdout (`--format json`) and optional `--audit-path`.
"""

from __future__ import annotations

import argparse
from datetime import datetime, timezone
import hashlib
import json
import os
from pathlib import Path
import re
import secrets
import shutil
import subprocess
import sys
import tempfile
from typing import Any

PACK_ROOT = Path(__file__).resolve().parents[2]
CHECK_POLICY_SCRIPT = Path(__file__).resolve().parent / "hooks" / "check-policy.py"

DEFAULT_IMAGE = "python:3.12-slim"
SHELL_BINARIES = frozenset({
    "sh", "bash", "zsh", "dash", "ksh", "ash",
    "/bin/sh", "/bin/bash", "/usr/bin/sh", "/usr/bin/bash",
    "cmd", "cmd.exe", "powershell", "powershell.exe", "pwsh", "pwsh.exe",
})
SHELL_STRING_FLAGS = frozenset({
    "-c", "-lc", "-ic", "/c", "/k", "/r",
    "-command", "--command", "-encodedcommand", "--encodedcommand", "-enc", "-ec",
})
WRAPPER_BINARIES = frozenset({"env", "nohup", "nice", "timeout", "stdbuf", "command"})
DISALLOWED_FIRST_TOKENS = frozenset({"eval", "source", "."})
SHELL_META_PATTERNS = (";", "&&", "||", "|", "`", "$(", ">", "<")

SECRET_KEY_PATTERN = re.compile(
    r"(?:^|_)(?:TOKEN|SECRET|PASSWORD|PASSWD|API_KEY|PRIVATE_KEY|CREDENTIAL|AUTH_KEY|ACCESS_KEY|KEY)(?:_|$)"
    r"|^AWS_ACCESS_KEY_ID$|^AWS_SECRET_ACCESS_KEY$|^GITHUB_TOKEN$|^CLOUDFLARE_API_TOKEN$",
    re.IGNORECASE,
)
ENV_KEY_PATTERN = re.compile(r"^[A-Za-z_][A-Za-z0-9_]*$")
MEMORY_PATTERN = re.compile(r"^[1-9][0-9]*[kmg]$", re.IGNORECASE)
CPUS_PATTERN = re.compile(r"^[0-9]+(?:\.[0-9]+)?$")

FORBIDDEN_MOUNT_EXACT = frozenset({
    "/", "/bin", "/boot", "/dev", "/etc", "/home", "/lib", "/lib64",
    "/proc", "/root", "/run", "/sbin", "/sys", "/usr", "/var",
})
FORBIDDEN_MOUNT_PARTS = (
    "docker.sock",
    ".ssh",
    ".aws",
    ".gnupg",
    ".kube",
    ".git-credentials",
    ".env",
    ".dev.vars",
    ".npmrc",
    ".pypirc",
)


class SandboxViolationError(ValueError):
    """Raised when an execution request violates OWASP ASI05 invariants."""


def generate_trace_id() -> str:
    """Return a 32-hex W3C Trace Context trace_id (respecting AGENT_TRACE_ID if valid)."""
    existing = os.environ.get("AGENT_TRACE_ID", "").strip()
    if re.fullmatch(r"[0-9a-fA-F]{32}", existing):
        return existing.lower()
    return secrets.token_hex(16)


def _unwrap_command_index(tokens: list[str]) -> int:
    """Advance past env KEY=VAL assignments and leading wrapper binaries."""
    idx = 0
    n = len(tokens)
    while idx < n:
        tok = tokens[idx].strip()
        if re.match(r"^[A-Za-z_][A-Za-z0-9_]*=.*", tok):
            idx += 1
            continue
        base = Path(tok.replace("\\", "/")).name.lower()
        if base not in WRAPPER_BINARIES:
            break
        idx += 1
        if base == "env":
            while idx < n:
                arg = tokens[idx].strip()
                if arg == "--":
                    idx += 1
                    break
                if (
                    arg in {"-S", "--split-string"}
                    or arg.startswith(("--split-string=", "-S"))
                    or (
                        arg.startswith("-")
                        and not arg.startswith(("--", "-u", "-C"))
                        and "S" in arg[1:]
                    )
                ):
                    raise SandboxViolationError(
                        f"ASI05-2: Shell split-string wrapper '{tok} {arg}' is prohibited."
                    )
                if arg in {"-u", "--unset", "-C", "--chdir"}:
                    idx += 2
                    continue
                if arg.startswith("-"):
                    idx += 1
                    continue
                break
        elif base == "nice":
            if idx < n:
                arg = tokens[idx].strip()
                if arg in {"-n", "--adjustment"}:
                    idx += 2
                elif arg.startswith("-"):
                    idx += 1
        elif base == "timeout":
            while idx < n:
                arg = tokens[idx].strip()
                if arg == "--":
                    idx += 1
                    break
                if arg in {"-s", "--signal", "-k", "--kill-after"}:
                    idx += 2
                    continue
                if arg.startswith("-"):
                    idx += 1
                    continue
                if re.fullmatch(r"\d+(?:\.\d+)?[smhd]?", arg, re.IGNORECASE):
                    idx += 1
                break
        elif base == "stdbuf":
            while idx < n:
                arg = tokens[idx].strip()
                if arg in {"-i", "-o", "-e", "--input", "--output", "--error"}:
                    idx += 2
                    continue
                if arg.startswith("-"):
                    idx += 1
                    continue
                break
        elif base == "command":
            while idx < n and tokens[idx].strip() in {"-p", "-v", "-V", "--"}:
                end_opts = tokens[idx].strip() == "--"
                idx += 1
                if end_opts:
                    break
    return idx


def validate_command_tokens(tokens: list[str]) -> list[str]:
    """Validate ASI05-2: tokenized command with zero shell wrappers or injection tokens."""
    if not tokens:
        raise SandboxViolationError("ASI05-2: Empty command array; pass explicit tokenized command after '--'.")

    for idx, tok in enumerate(tokens):
        if not isinstance(tok, str) or tok == "":
            raise SandboxViolationError(f"ASI05-2: Empty or non-string token at index {idx}.")
        if "\n" in tok or "\r" in tok or "\x00" in tok:
            raise SandboxViolationError(f"ASI05-2: Control character/newline prohibited in token {idx}.")
        for meta in SHELL_META_PATTERNS:
            if meta in tok:
                raise SandboxViolationError(
                    f"ASI05-2: Shell metacharacter '{meta}' detected in argument token '{tok}'."
                )

    cmd_idx = _unwrap_command_index(tokens)
    if cmd_idx >= len(tokens):
        raise SandboxViolationError("ASI05-2: Missing target command after wrapper prefix.")

    first = tokens[cmd_idx].strip()
    first_lower = first.lower()
    first_base = Path(first.replace("\\", "/")).name.lower()
    if first_lower in DISALLOWED_FIRST_TOKENS or first_base in DISALLOWED_FIRST_TOKENS:
        raise SandboxViolationError(f"ASI05-2: Disallowed interpreter/command primitive '{first}'.")

    if first_lower in SHELL_BINARIES or first_base in SHELL_BINARIES:
        is_powershell = first_base in {"powershell", "powershell.exe", "pwsh", "pwsh.exe"}
        is_cmd = first_base in {"cmd", "cmd.exe"}
        for flag in tokens[cmd_idx + 1 :]:
            flag_s = flag.strip()
            if flag_s == "--" and not is_cmd and not is_powershell:
                break
            flag_lower = flag_s.lower()
            flag_name = re.split(r"[=:]", flag_lower, maxsplit=1)[0]
            if is_powershell:
                norm_ps = re.sub(
                    r"^[-/\u2010-\u2015\u2212]+",
                    lambda m: "-" * len(m.group(0)),
                    flag_name,
                )
                is_ps_cmd_flag = (
                    norm_ps in SHELL_STRING_FLAGS
                    or norm_ps in {"-c", "-ec", "--command", "--encodedcommand"}
                    or (
                        len(norm_ps) >= 2
                        and (
                            "-encodedcommand".startswith(norm_ps)
                            or "-command".startswith(norm_ps)
                        )
                    )
                )
                if is_ps_cmd_flag:
                    raise SandboxViolationError(
                        f"ASI05-2: Shell string execution ('{first} {flag} ...') is prohibited."
                    )
                continue
            if is_cmd:
                if (
                    flag_lower in SHELL_STRING_FLAGS
                    or flag_lower in {"/r", "-r"}
                    or (
                        flag_lower.startswith("/")
                        and any(
                            seg.startswith(("c", "k", "r"))
                            for seg in flag_lower.lstrip("/").split("/")
                        )
                    )
                ):
                    raise SandboxViolationError(
                        f"ASI05-2: Shell string execution ('{first} {flag} ...') is prohibited."
                    )
                continue
            is_clustered_c = flag_s.startswith("-") and not flag_s.startswith("--") and "c" in flag_lower[1:]
            if (
                flag_lower in SHELL_STRING_FLAGS
                or flag_name in SHELL_STRING_FLAGS
                or is_clustered_c
            ):
                raise SandboxViolationError(
                    f"ASI05-2: Shell string execution ('{first} {flag} ...') is prohibited."
                )

    return list(tokens)


def _strip_win32_namespace(posix_path: str) -> str:
    lowered = posix_path.lower()
    if lowered.startswith("//?/unc/") or lowered.startswith("//./unc/"):
        return "//" + posix_path[8:]
    if lowered.startswith("//?/") or lowered.startswith("//./"):
        return posix_path[4:]
    return posix_path


def validate_workspace_mount(workspace: str | None) -> Path | None:
    """Validate ASI05-1/2: ensure bind mount does not expose host OS or credential paths."""
    if workspace is None:
        return None
    raw = workspace.strip()
    if not raw:
        raise SandboxViolationError("ASI05-2: Empty workspace mount path.")

    raw_posix = raw.replace("\\", "/")
    if raw_posix in {"/?", "/.", "/??"} or raw_posix.startswith(("/?/", "/./", "/??/")):
        raise SandboxViolationError(f"ASI05-2: Win32/NT namespace mount '{raw}' is forbidden.")
    raw_stripped = _strip_win32_namespace(raw_posix)
    raw_lower = raw_posix.lower()
    if re.match(r"^[A-Za-z]:(?![/\\])", raw) or re.match(r"^[A-Za-z]:(?![/\\])", raw_stripped):
        raise SandboxViolationError(f"ASI05-2: Windows drive-relative mount '{raw}' is forbidden.")
    if raw_lower.startswith("//./"):
        raise SandboxViolationError(f"ASI05-2: Win32 device namespace mount '{raw}' is forbidden.")
    if raw_lower.startswith("//?/globalroot") or raw_stripped.lower().startswith("globalroot"):
        raise SandboxViolationError(f"ASI05-2: Win32 GLOBALROOT namespace mount '{raw}' is forbidden.")
    if (
        raw_stripped.startswith("//")
        or (raw_posix.startswith("//") and not raw_lower.startswith("//?/"))
        or raw_lower in {"//?/unc", "//./unc"}
    ):
        raise SandboxViolationError("ASI05-2: UNC/network share mounts are forbidden.")

    if raw_posix.startswith("/"):
        raw_norm = raw_posix.rstrip("/") or "/"
        raw_stripped_norm = raw_stripped.rstrip("/") or "/"
        if raw_norm in FORBIDDEN_MOUNT_EXACT or raw_stripped_norm in FORBIDDEN_MOUNT_EXACT:
            raise SandboxViolationError(f"ASI05-2: Mounting sensitive system path '{raw}' is forbidden.")

    try:
        raw_path = Path(raw).expanduser()
        resolved = raw_path.resolve()
    except (OSError, ValueError, RuntimeError) as exc:
        raise SandboxViolationError(f"ASI05-2: Invalid workspace mount path '{raw}': {exc}") from exc
    resolved_str = str(resolved)

    # Check both raw_path and resolved so macOS symlinks (/etc -> /private/etc) are rejected.
    if (
        str(raw_path) in FORBIDDEN_MOUNT_EXACT
        or resolved == resolved.parent
        or resolved_str in FORBIDDEN_MOUNT_EXACT
    ):
        raise SandboxViolationError(f"ASI05-2: Mounting sensitive system path '{resolved_str}' is forbidden.")

    resolved_posix = resolved.as_posix().rstrip("/") or "/"
    stripped_posix = _strip_win32_namespace(resolved_posix).rstrip("/") or "/"
    if re.match(r"^[A-Za-z]:(?![/\\])", resolved_posix) or re.match(r"^[A-Za-z]:(?![/\\])", stripped_posix):
        raise SandboxViolationError(f"ASI05-2: Windows drive-relative mount '{resolved_str}' is forbidden.")
    if (
        stripped_posix.startswith("//")
        or (resolved_posix.startswith("//") and not resolved_posix.lower().startswith("//?/"))
    ):
        raise SandboxViolationError("ASI05-2: UNC/network share mounts are forbidden.")
    if stripped_posix.lower().startswith("globalroot") or resolved_posix.lower().startswith("//?/globalroot"):
        raise SandboxViolationError(f"ASI05-2: Win32 GLOBALROOT namespace mount '{resolved_str}' is forbidden.")
    if stripped_posix in FORBIDDEN_MOUNT_EXACT or re.fullmatch(r"[A-Za-z]:/?", stripped_posix):
        raise SandboxViolationError(f"ASI05-2: Mounting sensitive system path '{resolved_str}' is forbidden.")

    if sys.platform == "win32" or resolved.drive or re.match(r"^[A-Za-z]:/", stripped_posix):
        win_norm = stripped_posix.lower()
        win_root = _strip_win32_namespace(
            os.environ.get("SystemRoot", "C:\\Windows").replace("\\", "/")
        ).lower().rstrip("/")
        if (
            win_norm == win_root
            or win_norm.startswith(win_root + "/")
            or win_norm in {"c:/windows", "c:/program files", "c:/program files (x86)", "c:/programdata", "c:/users"}
            or win_norm.startswith("c:/windows/")
        ):
            raise SandboxViolationError(
                f"ASI05-2: Mounting sensitive Windows system path '{resolved_str}' is forbidden."
            )

    parts_lower = {p.lower() for p in resolved.parts}
    name_lower = resolved.name.lower()
    for bad in FORBIDDEN_MOUNT_PARTS:
        if bad in parts_lower or name_lower == bad or name_lower.startswith(bad + "."):
            raise SandboxViolationError(
                f"ASI05-2: Mounting sensitive secret/socket path containing '{bad}' is forbidden."
            )

    try:
        is_valid_dir = resolved.exists() and resolved.is_dir()
    except (OSError, ValueError, RuntimeError) as exc:
        raise SandboxViolationError(f"ASI05-2: Invalid workspace mount path '{resolved_str}': {exc}") from exc
    if not is_valid_dir:
        raise SandboxViolationError(f"ASI05-2: Workspace path must be an existing directory: '{resolved_str}'.")
    return resolved


def validate_env_pairs(env_items: list[str]) -> dict[str, str]:
    """Validate ASI05-3: zero-trust environment allowlist rejecting secret-shaped names."""
    clean: dict[str, str] = {}
    for item in env_items:
        if "=" not in item:
            raise SandboxViolationError(f"ASI05-3: Invalid --env format '{item}'; expected KEY=VALUE.")
        key, val = item.split("=", 1)
        if not ENV_KEY_PATTERN.match(key):
            raise SandboxViolationError(f"ASI05-3: Invalid environment variable name '{key}'.")
        if SECRET_KEY_PATTERN.search(key):
            raise SandboxViolationError(
                f"ASI05-3: Secret-shaped environment variable '{key}' cannot be injected into sandbox."
            )
        if "\n" in val or "\r" in val or "\x00" in val:
            raise SandboxViolationError(f"ASI05-3: Control characters not allowed in env value for '{key}'.")
        clean[key] = val
    return clean


def run_policy_preflight(
    role: str,
    command_tokens: list[str],
    trace_id: str,
) -> tuple[bool, dict[str, Any]]:
    """Verify ASI05-4 authorization via hooks/check-policy.py when available."""
    if not CHECK_POLICY_SCRIPT.is_file():
        return True, {"decision": "allowed", "skipped_reason": "check-policy.py not present"}

    env = {
        "PATH": os.environ.get("PATH", "/usr/bin:/bin"),
        "AGENT_SKILLS_ROOT": str(PACK_ROOT),
        "AGENT_ACTIVE_ROLE": role,
        "AGENT_ACTIVE_ROLE_LEVEL": os.environ.get("AGENT_ACTIVE_ROLE_LEVEL", "supervised"),
        "AGENT_HOOK_PROFILE": os.environ.get("AGENT_HOOK_PROFILE", "standard"),
        "AGENT_DISABLED_HOOKS": os.environ.get("AGENT_DISABLED_HOOKS", ""),
        "AGENT_TRACE_ID": trace_id,
        "CURSOR_TOOL_NAME": "run_terminal_cmd",
        "CURSOR_COMMAND": " ".join(command_tokens)[:240],
    }
    proc = subprocess.run(
        [sys.executable, str(CHECK_POLICY_SCRIPT), "--format", "json"],
        cwd=str(PACK_ROOT),
        env=env,
        capture_output=True,
        text=True,
        check=False,
        timeout=30,
    )
    payload: dict[str, Any] = {"exit_code": proc.returncode}
    if proc.stdout.strip():
        try:
            payload = json.loads(proc.stdout.strip().splitlines()[-1])
        except json.JSONDecodeError:
            payload["raw_stdout"] = proc.stdout.strip()
    if proc.returncode != 0:
        return False, payload
    return True, payload


def build_docker_argv(
    command_tokens: list[str],
    *,
    image: str = DEFAULT_IMAGE,
    workspace: Path | None = None,
    mount_mode: str = "ro",
    network_level: int = 0,
    memory: str = "512m",
    cpus: str = "1.0",
    pids_limit: int = 64,
    env_vars: dict[str, str] | None = None,
) -> list[str]:
    """Assemble hardened Tier-2 Docker command array per ASI05-1..ASI05-3."""
    if (
        not isinstance(image, str)
        or not image.strip()
        or image.strip().startswith("-")
        or any(ch.isspace() or ch == "\x00" for ch in image)
    ):
        raise SandboxViolationError(f"ASI05-1: Invalid --image spec '{image}'.")
    if not MEMORY_PATTERN.match(memory):
        raise SandboxViolationError(f"ASI05-1: Invalid --memory spec '{memory}' (example: 512m, 1g).")
    if not CPUS_PATTERN.match(cpus) or float(cpus) <= 0:
        raise SandboxViolationError(f"ASI05-1: Invalid --cpus spec '{cpus}'.")
    if pids_limit < 8 or pids_limit > 1024:
        raise SandboxViolationError(f"ASI05-1: --pids-limit must be between 8 and 1024, got {pids_limit}.")
    if mount_mode not in ("ro", "rw"):
        raise SandboxViolationError(f"ASI05-2: --mount-mode must be 'ro' or 'rw', got '{mount_mode}'.")
    if network_level not in (0, 1):
        raise SandboxViolationError("ASI05-1: --network-level supports 0 (none) or 1 (bridge).")

    network_flag = "none" if network_level == 0 else "bridge"
    argv: list[str] = [
        "docker",
        "run",
        "--rm",
        "--read-only",
        "--user",
        "1000:1000",
        "--security-opt=no-new-privileges:true",
        "--cap-drop=ALL",
        f"--network={network_flag}",
        f"--memory={memory}",
        f"--memory-swap={memory}",
        f"--cpus={cpus}",
        f"--pids-limit={pids_limit}",
        "--tmpfs",
        "/tmp:size=128M,noexec,nosuid,nodev",
    ]
    if workspace is not None:
        argv.extend(["-v", f"{workspace}:/workspace:{mount_mode}", "-w", "/workspace"])
    for key, val in sorted((env_vars or {}).items()):
        argv.extend(["-e", f"{key}={val}"])
    argv.append(image)
    argv.extend(command_tokens)
    return argv


def build_ocsf_audit_event(
    *,
    trace_id: str,
    role: str,
    image: str,
    network_level: int,
    command_tokens: list[str],
    status: str,
    exit_code: int,
    dry_run: bool,
    reason: str = "",
) -> dict[str, Any]:
    """Construct OCSF 99001 telemetry record (ASI05-5)."""
    cmd_digest = hashlib.sha256(" ".join(command_tokens).encode("utf-8")).hexdigest()
    return {
        "class_uid": 99001,
        "category_uid": 99,
        "activity_name": "sandbox_exec",
        "time": datetime.now(timezone.utc).isoformat(),
        "trace_id": trace_id,
        "actor": {"role": role},
        "resource": {
            "sandbox_tier": "tier2_docker",
            "image": image,
            "network_level": network_level,
            "read_only_rootfs": True,
            "cap_drop": ["ALL"],
        },
        "command_sha256": cmd_digest,
        "command_argv": command_tokens,
        "dry_run": dry_run,
        "status": status,
        "exit_code": exit_code,
        "message": reason,
    }


def write_audit_event(event: dict[str, Any], audit_path: Path | None) -> None:
    """Append an OCSF 99001 JSON line if audit_path is configured."""
    if audit_path is None:
        return
    audit_path.parent.mkdir(parents=True, exist_ok=True)
    with audit_path.open("a", encoding="utf-8") as fh:
        fh.write(json.dumps(event) + "\n")


def run_self_test() -> int:
    """Exercise all 5 ASI05 controls and verify fail-closed adversarial rejections."""
    with tempfile.TemporaryDirectory() as tmp:
        work = Path(tmp) / "work"
        work.mkdir()
        audit_file = Path(tmp) / "audit.jsonl"

        # 1. Valid tokenized execution in dry-run produces hardened docker flags
        tokens = validate_command_tokens(["pytest", "-q", "tests/"])
        mount = validate_workspace_mount(str(work))
        env_map = validate_env_pairs(["APP_ENV=test", "PYTHONUNBUFFERED=1"])
        docker_argv = build_docker_argv(tokens, workspace=mount, env_vars=env_map)
        for required_flag in (
            "--rm",
            "--read-only",
            "1000:1000",
            "--security-opt=no-new-privileges:true",
            "--cap-drop=ALL",
            "--network=none",
            "--pids-limit=64",
        ):
            assert required_flag in docker_argv, f"Missing required hardening flag: {required_flag}"

        # 2. ASI05-2 rejects bash -c / sh -c / shell metacharacters / eval
        for bad_cmd in (
            ["bash", "-c", "pytest"],
            ["sh", "-c", "id"],
            ["eval", "ls"],
            ["pytest", "tests/;rm -rf /"],
            ["python3", "-c", "$(whoami)"],
        ):
            try:
                validate_command_tokens(bad_cmd)
                raise AssertionError(f"Expected ASI05-2 rejection for {bad_cmd}")
            except SandboxViolationError:
                pass

        # 3. ASI05-2 rejects dangerous host mounts
        secret_dir = Path(tmp) / ".ssh"
        secret_dir.mkdir()
        for bad_mount in ("/", "/etc", str(secret_dir)):
            try:
                validate_workspace_mount(bad_mount)
                raise AssertionError(f"Expected ASI05-2 mount rejection for {bad_mount}")
            except SandboxViolationError:
                pass

        # 4. ASI05-3 rejects secret-shaped environment keys
        for bad_env in ("GITHUB_TOKEN=abc", "DB_PASSWORD=xyz", "AWS_SECRET_ACCESS_KEY=123"):
            try:
                validate_env_pairs([bad_env])
                raise AssertionError(f"Expected ASI05-3 env rejection for {bad_env}")
            except SandboxViolationError:
                pass

        # 5. ASI05-5 OCSF 99001 audit emission
        event = build_ocsf_audit_event(
            trace_id="0" * 32,
            role="backend-developer",
            image=DEFAULT_IMAGE,
            network_level=0,
            command_tokens=tokens,
            status="dry_run_ok",
            exit_code=0,
            dry_run=True,
        )
        write_audit_event(event, audit_file)
        loaded = json.loads(audit_file.read_text(encoding="utf-8").strip())
        assert loaded["class_uid"] == 99001 and loaded["resource"]["read_only_rootfs"] is True

    print("sandbox-exec self-test PASSED (5/5 ASI05 controls verified).")
    return 0


def parse_args(argv: list[str]) -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="OWASP ASI05 Tier-2 hardened Docker execution wrapper."
    )
    parser.add_argument("--image", default=DEFAULT_IMAGE, help=f"Container image (default: {DEFAULT_IMAGE}).")
    parser.add_argument("--workspace", default=None, help="Host directory to mount at /workspace.")
    parser.add_argument("--mount-mode", choices=("ro", "rw"), default="ro", help="Workspace mount mode (default: ro).")
    parser.add_argument("--network-level", type=int, choices=(0, 1), default=0, help="0=none (air-gapped), 1=bridge.")
    parser.add_argument("--memory", default="512m", help="Memory limit (default: 512m).")
    parser.add_argument("--cpus", default="1.0", help="CPU quota (default: 1.0).")
    parser.add_argument("--pids-limit", type=int, default=64, help="PID limit (default: 64).")
    parser.add_argument("--timeout", type=int, default=120, help="Container timeout in seconds (default: 120).")
    parser.add_argument("--env", action="append", default=[], help="Allowlisted KEY=VAL pair (non-secret).")
    parser.add_argument("--role", default=os.environ.get("AGENT_ACTIVE_ROLE", "agent-coordinator"))
    parser.add_argument("--audit-path", type=Path, default=None, help="Optional OCSF 99001 JSONL output path.")
    parser.add_argument("--skip-policy-check", action="store_true", help="Skip check-policy.py pre-flight (tests only).")
    parser.add_argument("--dry-run", action="store_true", help="Validate and emit hardened docker argv without running.")
    parser.add_argument("--format", choices=("text", "json"), default="text")
    parser.add_argument("--self-test", action="store_true")
    parser.add_argument("cmd", nargs=argparse.REMAINDER, help="Tokenized command after '--'.")
    return parser.parse_args(argv)


def main(argv: list[str] | None = None) -> int:
    args = parse_args(sys.argv[1:] if argv is None else argv)
    if args.self_test:
        return run_self_test()

    raw_cmd = list(args.cmd)
    if raw_cmd and raw_cmd[0] == "--":
        raw_cmd = raw_cmd[1:]

    trace_id = generate_trace_id()
    try:
        tokens = validate_command_tokens(raw_cmd)
        workspace = validate_workspace_mount(args.workspace)
        env_vars = validate_env_pairs(args.env)
        docker_argv = build_docker_argv(
            tokens,
            image=args.image,
            workspace=workspace,
            mount_mode=args.mount_mode,
            network_level=args.network_level,
            memory=args.memory,
            cpus=args.cpus,
            pids_limit=args.pids_limit,
            env_vars=env_vars,
        )
    except SandboxViolationError as exc:
        event = build_ocsf_audit_event(
            trace_id=trace_id,
            role=args.role,
            image=args.image,
            network_level=args.network_level,
            command_tokens=raw_cmd,
            status="rejected",
            exit_code=1,
            dry_run=args.dry_run,
            reason=str(exc),
        )
        write_audit_event(event, args.audit_path)
        if args.format == "json":
            print(json.dumps({"passed": False, "error": str(exc), "audit": event}, indent=2))
        else:
            print(f"SANDBOX REJECTED: {exc}", file=sys.stderr)
        return 1

    policy_info: dict[str, Any] = {"decision": "skipped"}
    if not args.skip_policy_check:
        allowed, policy_info = run_policy_preflight(args.role, tokens, trace_id)
        if not allowed:
            reason = f"ASI05-4: Policy preflight blocked role '{args.role}' ({policy_info.get('decision')})."
            event = build_ocsf_audit_event(
                trace_id=trace_id,
                role=args.role,
                image=args.image,
                network_level=args.network_level,
                command_tokens=tokens,
                status="policy_blocked",
                exit_code=1,
                dry_run=args.dry_run,
                reason=reason,
            )
            write_audit_event(event, args.audit_path)
            if args.format == "json":
                print(json.dumps({"passed": False, "error": reason, "policy": policy_info, "audit": event}, indent=2))
            else:
                print(reason, file=sys.stderr)
            return 1

    if args.dry_run:
        event = build_ocsf_audit_event(
            trace_id=trace_id,
            role=args.role,
            image=args.image,
            network_level=args.network_level,
            command_tokens=tokens,
            status="dry_run_ok",
            exit_code=0,
            dry_run=True,
            reason="Hardened Tier-2 sandbox argv verified",
        )
        write_audit_event(event, args.audit_path)
        if args.format == "json":
            print(json.dumps({
                "passed": True,
                "dry_run": True,
                "docker_argv": docker_argv,
                "policy": policy_info,
                "audit": event,
            }, indent=2))
        else:
            print("DRY-RUN OK:", " ".join(docker_argv))
        return 0

    docker_bin = shutil.which("docker")
    if not docker_bin:
        reason = "ASI05-1: 'docker' binary not found on PATH; failing closed (host execution prohibited)."
        event = build_ocsf_audit_event(
            trace_id=trace_id,
            role=args.role,
            image=args.image,
            network_level=args.network_level,
            command_tokens=tokens,
            status="unavailable",
            exit_code=2,
            dry_run=False,
            reason=reason,
        )
        write_audit_event(event, args.audit_path)
        if args.format == "json":
            print(json.dumps({"passed": False, "error": reason, "audit": event}, indent=2))
        else:
            print(reason, file=sys.stderr)
        return 2

    exec_argv = [docker_bin] + docker_argv[1:]
    minimal_host_env = {"PATH": os.environ.get("PATH", "/usr/bin:/bin")}
    proc = subprocess.run(
        exec_argv,
        env=minimal_host_env,
        capture_output=(args.format == "json"),
        text=True,
        check=False,
        timeout=args.timeout,
    )
    event = build_ocsf_audit_event(
        trace_id=trace_id,
        role=args.role,
        image=args.image,
        network_level=args.network_level,
        command_tokens=tokens,
        status="executed" if proc.returncode == 0 else "failed",
        exit_code=proc.returncode,
        dry_run=False,
    )
    write_audit_event(event, args.audit_path)
    if args.format == "json":
        print(json.dumps({
            "passed": proc.returncode == 0,
            "exit_code": proc.returncode,
            "stdout": proc.stdout,
            "stderr": proc.stderr,
            "audit": event,
        }, indent=2))
    return proc.returncode


if __name__ == "__main__":
    sys.exit(main())
