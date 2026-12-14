#!/usr/bin/env python3
"""Runtime Gates & TaskContract verification suite."""

from __future__ import annotations

from datetime import datetime, timedelta, timezone
import importlib.util
import json
import os
import subprocess
import sys
import tempfile
import time
import unittest
from pathlib import Path

try:
    from jsonschema import Draft202012Validator
except ImportError:  # pragma: no cover
    Draft202012Validator = None  # type: ignore[assignment]


REPO_ROOT = Path(__file__).resolve().parent.parent
SCRIPTS_DIR = REPO_ROOT / "core" / "scripts"
HOOKS_DIR = SCRIPTS_DIR / "hooks"
TASK_CONTRACT_SCHEMA = REPO_ROOT / "core" / "contracts" / "task-contract.schema.json"
TRACE_SPAN_SCHEMA = REPO_ROOT / "core" / "contracts" / "schemas" / "agent-trace-span.json"

TASK_CONTRACT_CLI = SCRIPTS_DIR / "task-contract.py"
LOG_TRACE_SPAN = HOOKS_DIR / "log-trace-span.py"
FINISH_GATE = HOOKS_DIR / "finish-gate.py"
CHECK_POLICY = HOOKS_DIR / "check-policy.py"
SANDBOX_EXEC = SCRIPTS_DIR / "sandbox-exec.py"


def _clean_env(extra: dict[str, str] | None = None) -> dict[str, str]:
    env = os.environ.copy()
    for key in (
        "AGENT_TASK_CONTRACT_PATH",
        "AGENT_TRACE_ID",
        "AGENT_SPANS_DIR",
        "AGENT_TRACE_SPANS_DIR",
        "AGENT_DISABLED_HOOKS",
        "AGENT_MAX_TOOL_CALLS",
        "AGENT_MAX_CONSECUTIVE_FAILURES",
        "AGENT_MAX_MISSING_PROGRESS_STEPS",
        "AGENT_MAX_TOKENS",
        "AGENT_MAX_COST_USD",
        "AGENT_HITL_ON_BUDGET_WARNING",
        "CURSOR_TOOL_NAME",
        "TOOL_NAME",
        "CURSOR_FILE_PATH",
        "FILE_PATH",
        "TARGET_FILE",
        "CURSOR_COMMAND",
        "TOOL_COMMAND",
        "AGENT_TOOL_EXIT_CODE",
        "AGENT_TOOL_STATUS",
        "AGENT_MODEL",
        "GEN_AI_USAGE_INPUT_TOKENS",
        "GEN_AI_USAGE_OUTPUT_TOKENS",
        "GEN_AI_USAGE_TOTAL_TOKENS",
        "AGENT_COST_USD",
    ):
        env.pop(key, None)
    env["AGENT_SKILLS_ROOT"] = str(REPO_ROOT)
    if extra:
        env.update(extra)
    return env


def _init_temp_git_repo(root: Path) -> None:
    subprocess.run(["git", "init"], cwd=str(root), capture_output=True, check=True)
    subprocess.run(["git", "config", "user.email", "test@example.com"], cwd=str(root), capture_output=True, check=True)
    subprocess.run(["git", "config", "user.name", "Test User"], cwd=str(root), capture_output=True, check=True)
    (root / "src").mkdir(parents=True, exist_ok=True)
    (root / "src" / "app.py").write_text("def value():\n    return 1\n", encoding="utf-8")
    (root / "README.md").write_text("# Temp Repo\n", encoding="utf-8")
    subprocess.run(["git", "add", "."], cwd=str(root), capture_output=True, check=True)
    subprocess.run(["git", "commit", "-m", "initial"], cwd=str(root), capture_output=True, check=True)
