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


class TestWave3ARuntimeGates(unittest.TestCase):
    """Comprehensive tests for TaskContract, OTel span extensions, finish-gate, check-policy, and sandbox fix."""

    def test_01_task_contract_schema_and_63_schema_pin(self) -> None:
        self.assertTrue(TASK_CONTRACT_SCHEMA.is_file())
        schema = json.loads(TASK_CONTRACT_SCHEMA.read_text(encoding="utf-8"))
        if Draft202012Validator is not None:
            Draft202012Validator.check_schema(schema)
            validator = Draft202012Validator(schema)
            for example in schema.get("examples", []):
                validator.validate(example)

        pinned_schemas = list((REPO_ROOT / "core" / "contracts" / "schemas").glob("*.json"))
        self.assertEqual(len(pinned_schemas), 63)

        st = subprocess.run(
            [sys.executable, str(TASK_CONTRACT_CLI), "--self-test"],
            cwd=str(REPO_ROOT),
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            check=False,
        )
        self.assertEqual(st.returncode, 0, st.stdout + st.stderr)

    def test_02_task_contract_cli_lifecycle_and_resolution(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            res_init = subprocess.run(
                [
                    sys.executable,
                    str(TASK_CONTRACT_CLI),
                    "init",
                    "--repo-root",
                    str(root),
                    "--task-id",
                    "t-001",
                    "--goal",
                    "Enforce runtime scope",
                    "--owns",
                    "src/**",
                    "tests/test_wave3a*.py",
                    "--forbidden-paths",
                    "src/secrets/**",
                    "--required-checks",
                    "pytest",
                    "--acceptance-criteria",
                    "All unit tests pass",
                    "--max-tool-calls",
                    "25",
                    "--max-cost-usd",
                    "3.5",
                ],
                capture_output=True,
                text=True,
                encoding="utf-8",
                errors="replace",
                check=False,
            )
            self.assertEqual(res_init.returncode, 0, res_init.stdout + res_init.stderr)
            default_contract = root / ".agent" / "task-contract.json"
            self.assertTrue(default_contract.is_file())

            res_val = subprocess.run(
                [sys.executable, str(TASK_CONTRACT_CLI), "validate", "--repo-root", str(root)],
                capture_output=True,
                text=True,
                encoding="utf-8",
                errors="replace",
                check=False,
            )
            self.assertEqual(res_val.returncode, 0, res_val.stdout + res_val.stderr)

            res_show = subprocess.run(
                [sys.executable, str(TASK_CONTRACT_CLI), "show", "--repo-root", str(root), "--format", "json"],
                capture_output=True,
                text=True,
                encoding="utf-8",
                errors="replace",
                check=False,
            )
            self.assertEqual(res_show.returncode, 0, res_show.stdout + res_show.stderr)
            shown = json.loads(res_show.stdout)
            self.assertEqual(shown["task_id"], "t-001")

            res_owns_ok = subprocess.run(
                [
                    sys.executable,
                    str(TASK_CONTRACT_CLI),
                    "check-owns",
                    "--repo-root",
                    str(root),
                    "src/module.py",
                    r"src\sub\helper.py",
                    "tests/test_wave3a_runtime_gates.py",
                ],
                capture_output=True,
                text=True,
                encoding="utf-8",
                errors="replace",
                check=False,
            )
            self.assertEqual(res_owns_ok.returncode, 0, res_owns_ok.stdout + res_owns_ok.stderr)

            for bad_path in ("README.md", "src/secrets/token.txt", "../outside.py"):
                res_owns_bad = subprocess.run(
                    [sys.executable, str(TASK_CONTRACT_CLI), "check-owns", "--repo-root", str(root), bad_path],
                    capture_output=True,
                    text=True,
                    encoding="utf-8",
                    errors="replace",
                    check=False,
                )
                self.assertEqual(res_owns_bad.returncode, 1, f"Expected violation for {bad_path}: {res_owns_bad.stdout}")

            # Resolution precedence: --contract > AGENT_TASK_CONTRACT_PATH > .agent/task-contract.json
            env_contract = root / "env-contract.json"
            env_data = dict(shown)
            env_data["task_id"] = "env-override"
            env_contract.write_text(json.dumps(env_data), encoding="utf-8")

            cli_contract = root / "cli-contract.json"
            cli_data = dict(shown)
            cli_data["task_id"] = "cli-override"
            cli_contract.write_text(json.dumps(cli_data), encoding="utf-8")

            res_env = subprocess.run(
                [sys.executable, str(TASK_CONTRACT_CLI), "show", "--repo-root", str(root), "--format", "json"],
                env=_clean_env({"AGENT_TASK_CONTRACT_PATH": str(env_contract)}),
                capture_output=True,
                text=True,
                check=False,
            )
            self.assertEqual(json.loads(res_env.stdout)["task_id"], "env-override")

            res_cli = subprocess.run(
                [
                    sys.executable,
                    str(TASK_CONTRACT_CLI),
                    "show",
                    "--repo-root",
                    str(root),
                    "--contract",
                    str(cli_contract),
                    "--format",
                    "json",
                ],
                env=_clean_env({"AGENT_TASK_CONTRACT_PATH": str(env_contract)}),
                capture_output=True,
                text=True,
                check=False,
            )
            self.assertEqual(json.loads(res_cli.stdout)["task_id"], "cli-override")

            # Negative validation
            bad_contract = root / "bad.json"
            bad_contract.write_text(json.dumps({"schema_version": "1.0", "task_id": "bad"}), encoding="utf-8")
            res_bad = subprocess.run(
                [sys.executable, str(TASK_CONTRACT_CLI), "validate", "--contract", str(bad_contract)],
                capture_output=True,
                text=True,
                check=False,
            )
            self.assertEqual(res_bad.returncode, 1)

    def test_03_log_trace_span_extension_and_schema(self) -> None:
        st = subprocess.run(
            [sys.executable, str(LOG_TRACE_SPAN), "--self-test"],
            cwd=str(REPO_ROOT),
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            check=False,
        )
        self.assertEqual(st.returncode, 0, st.stdout + st.stderr)

        span_schema = json.loads(TRACE_SPAN_SCHEMA.read_text(encoding="utf-8"))
        with tempfile.TemporaryDirectory() as tmp:
            spans_dir = Path(tmp) / "spans"
            # Empty AGENT_TRACE_ID must generate fresh non-zero trace ID
            env_fresh = _clean_env({
                "AGENT_SPANS_DIR": str(spans_dir),
                "AGENT_TRACE_ID": "",
                "CURSOR_TOOL_NAME": "edit_file",
                "CURSOR_FILE_PATH": r"src\app.py",
                "AGENT_TOOL_EXIT_CODE": "0",
                "AGENT_MODEL": "claude-3-7-sonnet",
                "GEN_AI_USAGE_INPUT_TOKENS": "2000",
                "GEN_AI_USAGE_OUTPUT_TOKENS": "1000",
            })
            p1 = subprocess.run(
                [sys.executable, str(LOG_TRACE_SPAN)],
                env=env_fresh,
                capture_output=True,
                text=True,
                check=False,
            )
            self.assertEqual(p1.returncode, 0, p1.stderr)
            files = list(spans_dir.glob("*.jsonl"))
            self.assertEqual(len(files), 1)
            self.assertNotEqual(files[0].stem, "0" * 32)
            span1 = json.loads(files[0].read_text(encoding="utf-8").strip())
            self.assertEqual(span1["status"], "ok")
            self.assertEqual(span1["attributes"]["file_path"], "src/app.py")
            self.assertEqual(span1["attributes"]["exit_code"], 0)
            self.assertEqual(span1["attributes"]["total_tokens"], 3000)
            self.assertGreater(span1["attributes"]["cost_usd"], 0.0)
            if Draft202012Validator is not None:
                Draft202012Validator(span_schema).validate(span1)

            # Secondary env var AGENT_TRACE_SPANS_DIR + error exit code via stdin JSON fallback
            spans_dir_2 = Path(tmp) / "spans2"
            trace_id = "c" * 32
            env_err = _clean_env({
                "AGENT_TRACE_SPANS_DIR": str(spans_dir_2),
                "AGENT_TRACE_ID": trace_id,
            })
            stdin_json = json.dumps({
                "tool_name": "Bash",
                "hook_event_name": "PostToolUse",
                "tool_input": {"command": "pytest -q"},
                "tool_response": {"exit_code": 1},
            })
            p2 = subprocess.run(
                [sys.executable, str(LOG_TRACE_SPAN)],
                input=stdin_json,
                env=env_err,
                capture_output=True,
                text=True,
                check=False,
            )
            self.assertEqual(p2.returncode, 0, p2.stderr)
            span2 = json.loads((spans_dir_2 / f"{trace_id}.jsonl").read_text(encoding="utf-8").strip())
            self.assertEqual(span2["status"], "error")
            self.assertEqual(span2["attributes"]["command"], "pytest -q")
            self.assertEqual(span2["attributes"]["exit_code"], 1)
            if Draft202012Validator is not None:
                Draft202012Validator(span_schema).validate(span2)

    def test_04_finish_gate_self_test_passthrough_and_disabled(self) -> None:
        st = subprocess.run(
            [sys.executable, str(FINISH_GATE), "--self-test"],
            cwd=str(REPO_ROOT),
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            check=False,
        )
        self.assertEqual(st.returncode, 0, st.stdout + st.stderr)

        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            _init_temp_git_repo(root)

            res_pass = subprocess.run(
                [sys.executable, str(FINISH_GATE), "--repo-root", str(root), "--format", "json"],
                env=_clean_env(),
                capture_output=True,
                text=True,
                check=False,
            )
            self.assertEqual(res_pass.returncode, 0, res_pass.stdout + res_pass.stderr)
            self.assertEqual(json.loads(res_pass.stdout)["mode"], "pass-through")

            res_strict = subprocess.run(
                [sys.executable, str(FINISH_GATE), "--repo-root", str(root), "--strict", "--format", "json"],
                env=_clean_env(),
                capture_output=True,
                text=True,
                check=False,
            )
            self.assertEqual(res_strict.returncode, 1)

            res_dis = subprocess.run(
                [sys.executable, str(FINISH_GATE), "--repo-root", str(root), "--strict", "--format", "json"],
                env=_clean_env({"AGENT_DISABLED_HOOKS": "finish-gate"}),
                capture_output=True,
                text=True,
                check=False,
            )
            self.assertEqual(res_dis.returncode, 0)
            self.assertTrue(json.loads(res_dis.stdout)["skipped"])

    def test_05_finish_gate_passes_fresh_post_edit_verification(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            _init_temp_git_repo(root)
            trace_id = "d" * 32
            spans_dir = root / "spans"
            spans_dir.mkdir()
            contract_path = root / ".agent" / "task-contract.json"
            contract_path.parent.mkdir(parents=True, exist_ok=True)
            contract_path.write_text(
                json.dumps({
                    "schema_version": "1.0",
                    "task_id": "fg-pass",
                    "goal": "Modify src/app.py and verify",
                    "owns": ["src/**"],
                    "required_checks": [{"name": "pytest", "command_pattern": "pytest", "required": True}],
                    "acceptance_criteria": ["pytest passes"],
                    "budgets": {"max_tool_calls": 50},
                    "trace_id": trace_id,
                }),
                encoding="utf-8",
            )
            (root / "src" / "app.py").write_text("def value():\n    return 2\n", encoding="utf-8")
            now_utc = datetime.now(timezone.utc)
            t_edit = (now_utc - timedelta(seconds=30)).isoformat().replace("+00:00", "Z")
            t_pass = (now_utc + timedelta(seconds=5)).isoformat().replace("+00:00", "Z")

            span_file = spans_dir / f"{trace_id}.jsonl"
            span_file.write_text(
                "\n".join([
                    json.dumps({
                        "trace_id": trace_id,
                        "span_id": "1" * 16,
                        "role": "backend-developer",
                        "operation": "edit_file",
                        "start_time": t_edit,
                        "end_time": t_edit,
                        "status": "ok",
                        "attributes": {"hook": "afterFileEdit", "tool_name": "edit_file", "file_path": "src/app.py"},
                    }),
                    json.dumps({
                        "trace_id": trace_id,
                        "span_id": "2" * 16,
                        "role": "backend-developer",
                        "operation": "run_terminal_cmd",
                        "start_time": t_pass,
                        "end_time": t_pass,
                        "status": "ok",
                        "attributes": {"hook": "postToolUse", "command": "pytest tests/ -q", "exit_code": 0},
                    }),
                ]) + "\n",
                encoding="utf-8",
            )

            res = subprocess.run(
                [sys.executable, str(FINISH_GATE), "--repo-root", str(root), "--format", "json"],
                env=_clean_env({"AGENT_TRACE_SPANS_DIR": str(spans_dir)}),
                capture_output=True,
                text=True,
                check=False,
            )
            self.assertEqual(res.returncode, 0, res.stdout + res.stderr)
            self.assertTrue(json.loads(res.stdout)["passed"])

    def test_06_finish_gate_blocks_missing_stale_and_failed_evidence(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            _init_temp_git_repo(root)
            trace_id = "e" * 32
            spans_dir = root / "spans"
            spans_dir.mkdir()
            contract_path = root / "contract.json"
            contract_path.write_text(
                json.dumps({
                    "schema_version": "1.0",
                    "task_id": "fg-fail",
                    "goal": "Test failure modes",
                    "owns": ["src/**"],
                    "required_checks": ["pytest"],
                    "acceptance_criteria": ["pytest passes"],
                    "budgets": {"max_tool_calls": 50},
                    "trace_id": trace_id,
                }),
                encoding="utf-8",
            )
            (root / "src" / "app.py").write_text("def value():\n    return 3\n", encoding="utf-8")
            span_file = spans_dir / f"{trace_id}.jsonl"
            env = _clean_env({"AGENT_SPANS_DIR": str(spans_dir)})

            # (a) Edit span only -> missing_evidence
            edit_span = json.dumps({
                "trace_id": trace_id,
                "span_id": "1" * 16,
                "role": "backend-developer",
                "operation": "edit_file",
                "start_time": "2026-12-03T10:05:00Z",
                "end_time": "2026-12-03T10:05:00Z",
                "status": "ok",
                "attributes": {"hook": "afterFileEdit", "tool_name": "edit_file", "file_path": "src/app.py"},
            })
            span_file.write_text(edit_span + "\n", encoding="utf-8")
            r_miss = subprocess.run(
                [sys.executable, str(FINISH_GATE), "--repo-root", str(root), "--contract", str(contract_path)],
                env=env,
                capture_output=True,
                text=True,
                check=False,
            )
            self.assertEqual(r_miss.returncode, 1)
            self.assertEqual(json.loads(r_miss.stdout)["violations"][0]["type"], "missing_evidence")

            # (b) Verify before edit -> stale_evidence
            early_pass = json.dumps({
                "trace_id": trace_id,
                "span_id": "2" * 16,
                "role": "backend-developer",
                "operation": "run_terminal_cmd",
                "start_time": "2026-12-03T10:00:00Z",
                "end_time": "2026-12-03T10:00:05Z",
                "status": "ok",
                "attributes": {"hook": "postToolUse", "command": "pytest -q", "exit_code": 0},
            })
            span_file.write_text(early_pass + "\n" + edit_span + "\n", encoding="utf-8")
            r_stale = subprocess.run(
                [sys.executable, str(FINISH_GATE), "--repo-root", str(root), "--contract", str(contract_path)],
                env=env,
                capture_output=True,
                text=True,
                check=False,
            )
            self.assertEqual(r_stale.returncode, 1)
            self.assertEqual(json.loads(r_stale.stdout)["violations"][0]["type"], "stale_evidence")

            # (c) Failed verify after edit -> failed_check
            fail_after = json.dumps({
                "trace_id": trace_id,
                "span_id": "3" * 16,
                "role": "backend-developer",
                "operation": "run_terminal_cmd",
                "start_time": "2026-12-03T10:06:00Z",
                "end_time": "2026-12-03T10:06:05Z",
                "status": "error",
                "attributes": {"hook": "postToolUse", "command": "pytest -q", "exit_code": 1},
            })
            span_file.write_text(edit_span + "\n" + fail_after + "\n", encoding="utf-8")
            r_fail = subprocess.run(
                [sys.executable, str(FINISH_GATE), "--repo-root", str(root), "--contract", str(contract_path)],
                env=env,
                capture_output=True,
                text=True,
                check=False,
            )
            self.assertEqual(r_fail.returncode, 1)
            self.assertEqual(json.loads(r_fail.stdout)["violations"][0]["type"], "failed_check")

            # (d) Passing verify followed by trailing failure -> failed_check
            pass_after = json.dumps({
                "trace_id": trace_id,
                "span_id": "4" * 16,
                "role": "backend-developer",
                "operation": "run_terminal_cmd",
                "start_time": "2026-12-03T10:05:30Z",
                "end_time": "2026-12-03T10:05:35Z",
                "status": "ok",
                "attributes": {"hook": "postToolUse", "command": "pytest -q", "exit_code": 0},
            })
            span_file.write_text(edit_span + "\n" + pass_after + "\n" + fail_after + "\n", encoding="utf-8")
            r_trail = subprocess.run(
                [sys.executable, str(FINISH_GATE), "--repo-root", str(root), "--contract", str(contract_path)],
                env=env,
                capture_output=True,
                text=True,
                check=False,
            )
            self.assertEqual(r_trail.returncode, 1)
            self.assertEqual(json.loads(r_trail.stdout)["violations"][0]["type"], "failed_check")

    def test_07_finish_gate_blocks_out_of_scope_and_forbidden_paths(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            _init_temp_git_repo(root)
            trace_id = "f" * 32
            spans_dir = root / "spans"
            spans_dir.mkdir()
            contract_path = root / "contract.json"
            contract_path.write_text(
                json.dumps({
                    "schema_version": "1.0",
                    "task_id": "fg-scope",
                    "goal": "Enforce owns and forbidden_paths",
                    "owns": ["src/**"],
                    "forbidden_paths": ["src/secrets/**"],
                    "required_checks": ["pytest"],
                    "acceptance_criteria": ["pytest passes"],
                    "budgets": {"max_tool_calls": 50},
                    "trace_id": trace_id,
                }),
                encoding="utf-8",
            )
            t_pass = (datetime.now(timezone.utc) + timedelta(seconds=5)).isoformat().replace("+00:00", "Z")
            span_file = spans_dir / f"{trace_id}.jsonl"
            span_file.write_text(
                json.dumps({
                    "trace_id": trace_id,
                    "span_id": "1" * 16,
                    "role": "backend-developer",
                    "operation": "run_terminal_cmd",
                    "start_time": t_pass,
                    "end_time": t_pass,
                    "status": "ok",
                    "attributes": {"hook": "postToolUse", "command": "pytest -q", "exit_code": 0},
                }) + "\n",
                encoding="utf-8",
            )

            # Out-of-scope file
            (root / "README.md").write_text("# changed outside scope\n", encoding="utf-8")
            r_oos = subprocess.run(
                [sys.executable, str(FINISH_GATE), "--repo-root", str(root), "--contract", str(contract_path)],
                env=_clean_env({"AGENT_SPANS_DIR": str(spans_dir)}),
                capture_output=True,
                text=True,
                check=False,
            )
            self.assertEqual(r_oos.returncode, 1)
            self.assertTrue(any(v["type"] == "out_of_scope" for v in json.loads(r_oos.stdout)["violations"]))

            # Forbidden path inside owns
            (root / "README.md").write_text("# Temp Repo\n", encoding="utf-8")
            (root / "src" / "secrets").mkdir()
            (root / "src" / "secrets" / "api.key").write_text("secret\n", encoding="utf-8")
            r_forb = subprocess.run(
                [sys.executable, str(FINISH_GATE), "--repo-root", str(root), "--contract", str(contract_path)],
                env=_clean_env({"AGENT_SPANS_DIR": str(spans_dir)}),
                capture_output=True,
                text=True,
                check=False,
            )
            self.assertEqual(r_forb.returncode, 1)
            self.assertTrue(any(v["type"] == "forbidden_path" for v in json.loads(r_forb.stdout)["violations"]))

    def test_08_check_policy_self_test_and_passthrough(self) -> None:
        st = subprocess.run(
            [sys.executable, str(CHECK_POLICY), "--self-test"],
            cwd=str(REPO_ROOT),
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            check=False,
        )
        self.assertEqual(st.returncode, 0, st.stdout + st.stderr)

        with tempfile.TemporaryDirectory() as tmp:
            env = _clean_env({
                "AGENT_ACTIVE_ROLE": "backend-developer",
                "CURSOR_TOOL_NAME": "write_file",
                "CURSOR_FILE_PATH": "README.md",
                "AGENT_TRACE_ID": "1234567890abcdef1234567890abcdef",
            })
            res = subprocess.run(
                [sys.executable, str(CHECK_POLICY), "--repo-root", tmp, "--format", "json"],
                env=env,
                capture_output=True,
                text=True,
                check=False,
            )
            self.assertEqual(res.returncode, 0, res.stdout + res.stderr)
            self.assertEqual(json.loads(res.stdout)["decision"], "allowed")

    def test_09_check_policy_enforces_task_contract_owns_and_forbidden(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            contract_path = root / "contract.json"
            contract_path.write_text(
                json.dumps({
                    "schema_version": "1.0",
                    "task_id": "cp-owns",
                    "goal": "Test owns enforcement",
                    "owns": ["src/**"],
                    "forbidden_paths": ["src/secrets/**"],
                    "required_checks": ["pytest"],
                    "acceptance_criteria": ["pass"],
                    "budgets": {"max_tool_calls": 50},
                }),
                encoding="utf-8",
            )
            base_env = _clean_env({
                "AGENT_ACTIVE_ROLE": "backend-developer",
                "AGENT_TASK_CONTRACT_PATH": str(contract_path),
            })

            r_ok = subprocess.run(
                [sys.executable, str(CHECK_POLICY), "--repo-root", str(root), "--format", "json"],
                env={**base_env, "CURSOR_TOOL_NAME": "edit_file", "CURSOR_FILE_PATH": "src/app.py"},
                capture_output=True,
                text=True,
                check=False,
            )
            self.assertEqual(r_ok.returncode, 0, r_ok.stdout)

            r_oos = subprocess.run(
                [sys.executable, str(CHECK_POLICY), "--repo-root", str(root), "--format", "json"],
                env={**base_env, "CURSOR_TOOL_NAME": "edit_file", "CURSOR_FILE_PATH": "README.md"},
                capture_output=True,
                text=True,
                check=False,
            )
            self.assertEqual(r_oos.returncode, 1, r_oos.stdout)

            r_forb = subprocess.run(
                [sys.executable, str(CHECK_POLICY), "--repo-root", str(root), "--format", "json"],
                env={**base_env, "CURSOR_TOOL_NAME": "edit_file", "CURSOR_FILE_PATH": "src/secrets/key.txt"},
                capture_output=True,
                text=True,
                check=False,
            )
            self.assertEqual(r_forb.returncode, 1, r_forb.stdout)

            # Read tools are not blocked by owns, even via stdin JSON fallback
            r_read = subprocess.run(
                [sys.executable, str(CHECK_POLICY), "--repo-root", str(root), "--format", "json"],
                input=json.dumps({"tool_name": "read_file", "tool_input": {"file_path": "README.md"}}),
                env=base_env,
                capture_output=True,
                text=True,
                check=False,
            )
            self.assertEqual(r_read.returncode, 0, r_read.stdout)

    def test_10_check_policy_spend_rails_and_circuit_breaker(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            spans_dir = root / "spans"
            spans_dir.mkdir()
            trace_id = "9" * 32
            span_file = spans_dir / f"{trace_id}.jsonl"
            contract_path = root / "contract.json"
            contract_path.write_text(
                json.dumps({
                    "schema_version": "1.0",
                    "task_id": "cp-budgets",
                    "goal": "Test spend rails and circuit breaker",
                    "owns": ["src/**"],
                    "required_checks": ["pytest"],
                    "acceptance_criteria": ["pass"],
                    "budgets": {
                        "max_tool_calls": 5,
                        "max_consecutive_failures": 2,
                        "max_missing_progress_steps": 3,
                        "max_tokens": 1000,
                        "max_cost_usd": 1.0,
                        "hitl_on_budget_warning": True,
                    },
                    "trace_id": trace_id,
                }),
                encoding="utf-8",
            )
            env = _clean_env({
                "AGENT_ACTIVE_ROLE": "backend-developer",
                "AGENT_TASK_CONTRACT_PATH": str(contract_path),
                "AGENT_TRACE_SPANS_DIR": str(spans_dir),
                "CURSOR_TOOL_NAME": "edit_file",
                "CURSOR_FILE_PATH": "src/app.py",
            })

            # 1. max_cost_usd 80% warning -> exit 2 HITL
            span_file.write_text(
                json.dumps({
                    "trace_id": trace_id,
                    "span_id": "1" * 16,
                    "role": "backend-developer",
                    "operation": "edit_file",
                    "status": "ok",
                    "attributes": {"hook": "afterFileEdit", "total_tokens": 100, "cost_usd": 0.85},
                }) + "\n",
                encoding="utf-8",
            )
            r_warn = subprocess.run([sys.executable, str(CHECK_POLICY), "--repo-root", str(root)], env=env, capture_output=True, text=True, check=False)
            self.assertEqual(r_warn.returncode, 2, r_warn.stdout)

            # 2. max_cost_usd hard ceiling -> exit 1
            span_file.write_text(
                json.dumps({
                    "trace_id": trace_id,
                    "span_id": "2" * 16,
                    "role": "backend-developer",
                    "operation": "edit_file",
                    "status": "ok",
                    "attributes": {"hook": "afterFileEdit", "total_tokens": 100, "cost_usd": 1.05},
                }) + "\n",
                encoding="utf-8",
            )
            r_cost = subprocess.run([sys.executable, str(CHECK_POLICY), "--repo-root", str(root)], env=env, capture_output=True, text=True, check=False)
            self.assertEqual(r_cost.returncode, 1, r_cost.stdout)

            # 3. max_tokens exceeded -> exit 1
            span_file.write_text(
                json.dumps({
                    "trace_id": trace_id,
                    "span_id": "3" * 16,
                    "role": "backend-developer",
                    "operation": "edit_file",
                    "status": "ok",
                    "attributes": {"hook": "afterFileEdit", "total_tokens": 1000, "cost_usd": 0.01},
                }) + "\n",
                encoding="utf-8",
            )
            r_tok = subprocess.run([sys.executable, str(CHECK_POLICY), "--repo-root", str(root)], env=env, capture_output=True, text=True, check=False)
            self.assertEqual(r_tok.returncode, 1, r_tok.stdout)

            # 4. max_tool_calls exceeded -> exit 1
            span_file.write_text(
                "\n".join(
                    json.dumps({
                        "trace_id": trace_id,
                        "span_id": f"{i:016x}",
                        "role": "backend-developer",
                        "operation": "edit_file",
                        "status": "ok",
                        "attributes": {"hook": "afterFileEdit"},
                    })
                    for i in range(5)
                ) + "\n",
                encoding="utf-8",
            )
            r_calls = subprocess.run([sys.executable, str(CHECK_POLICY), "--repo-root", str(root)], env=env, capture_output=True, text=True, check=False)
            self.assertEqual(r_calls.returncode, 1, r_calls.stdout)

            # 5. max_consecutive_failures trip -> exit 2 HITL
            span_file.write_text(
                "\n".join([
                    json.dumps({"trace_id": trace_id, "span_id": "a" * 16, "role": "backend-developer", "operation": "run_terminal_cmd", "status": "error", "attributes": {"exit_code": 1}}),
                    json.dumps({"trace_id": trace_id, "span_id": "b" * 16, "role": "backend-developer", "operation": "run_terminal_cmd", "status": "error", "attributes": {"exit_code": 1}}),
                ]) + "\n",
                encoding="utf-8",
            )
            r_fail = subprocess.run([sys.executable, str(CHECK_POLICY), "--repo-root", str(root)], env=env, capture_output=True, text=True, check=False)
            self.assertEqual(r_fail.returncode, 2, r_fail.stdout)

            # 6. max_missing_progress_steps trip -> exit 2 HITL
            span_file.write_text(
                "\n".join(
                    json.dumps({"trace_id": trace_id, "span_id": f"{i + 10:016x}", "role": "backend-developer", "operation": "read_file", "status": "ok", "attributes": {"tool_name": "read_file"}})
                    for i in range(3)
                ) + "\n",
                encoding="utf-8",
            )
            r_noprog = subprocess.run([sys.executable, str(CHECK_POLICY), "--repo-root", str(root)], env=env, capture_output=True, text=True, check=False)
            self.assertEqual(r_noprog.returncode, 2, r_noprog.stdout)

    def test_11_sandbox_exec_windows_root_rejection(self) -> None:
        st = subprocess.run(
            [sys.executable, str(SANDBOX_EXEC), "--self-test"],
            cwd=str(REPO_ROOT),
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            check=False,
        )
        self.assertEqual(st.returncode, 0, st.stdout + st.stderr)

        for bad_ws in ("/", "/etc"):
            res = subprocess.run(
                [sys.executable, str(SANDBOX_EXEC), "--dry-run", "--skip-policy-check", "--workspace", bad_ws, "--", "ls"],
                capture_output=True,
                text=True,
                check=False,
            )
            self.assertNotEqual(res.returncode, 0, f"Expected mount rejection for {bad_ws}")

    def test_12_hooks_wiring_cursor_and_claude(self) -> None:
        cursor_live = json.loads((REPO_ROOT / ".cursor" / "hooks.json").read_text(encoding="utf-8"))
        cursor_tpl = json.loads((REPO_ROOT / "adapters" / "cursor" / "hooks.template.json").read_text(encoding="utf-8"))
        for cfg in (cursor_live, cursor_tpl):
            hooks = cfg.get("hooks", {})
            self.assertEqual(len(hooks), 10)
            stop_cmds = [entry.get("command", "") for entry in hooks.get("stop", [])]
            self.assertTrue(any("finish-gate.py" in c for c in stop_cmds))
            self.assertTrue(any("log-trace-span.py" in c for c in stop_cmds))

        claude_tpl = json.loads((REPO_ROOT / "adapters" / "claude" / "settings.template.json").read_text(encoding="utf-8"))
        c_hooks = claude_tpl.get("hooks", {})
        for ev in ("SessionStart", "PreToolUse", "PostToolUse", "Stop"):
            self.assertIn(ev, c_hooks)
            self.assertTrue(c_hooks[ev])

        post_cmds = [h.get("command", "") for entry in c_hooks["PostToolUse"] for h in entry.get("hooks", [])]
        stop_cmds = [h.get("command", "") for entry in c_hooks["Stop"] for h in entry.get("hooks", [])]
        self.assertTrue(any("log-trace-span.py" in c for c in post_cmds))
        self.assertTrue(any("finish-gate.py" in c for c in stop_cmds))

    def test_13_check_policy_empty_env_falls_back_to_secondary_and_stdin(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            contract_path = root / "contract.json"
            contract_path.write_text(
                json.dumps({
                    "schema_version": "1.0",
                    "task_id": "cp-empty-env",
                    "goal": "Verify empty env var fallback",
                    "owns": ["src/**"],
                    "required_checks": ["pytest"],
                    "acceptance_criteria": ["pass"],
                    "budgets": {"max_tool_calls": 50},
                }),
                encoding="utf-8",
            )
            env_stdin = _clean_env({
                "AGENT_ACTIVE_ROLE": "backend-developer",
                "AGENT_TASK_CONTRACT_PATH": str(contract_path),
                "CURSOR_TOOL_NAME": "",
                "TOOL_NAME": "   ",
                "CURSOR_FILE_PATH": "",
                "FILE_PATH": "",
                "CURSOR_COMMAND": "",
            })
            r_oos = subprocess.run(
                [sys.executable, str(CHECK_POLICY), "--repo-root", str(root), "--format", "json"],
                input=json.dumps({"tool_name": "edit_file", "tool_input": {"file_path": "README.md"}}),
                env=env_stdin,
                capture_output=True,
                text=True,
                check=False,
            )
            self.assertEqual(r_oos.returncode, 1, r_oos.stdout + r_oos.stderr)
            out_oos = json.loads(r_oos.stdout)
            self.assertEqual(out_oos["tool"], "edit_file")
            self.assertEqual(out_oos["owns_check"]["violation"], "owns_violation")

            env_secondary = _clean_env({
                "AGENT_ACTIVE_ROLE": "backend-developer",
                "AGENT_TASK_CONTRACT_PATH": str(contract_path),
                "CURSOR_TOOL_NAME": "",
                "TOOL_NAME": "edit_file",
                "CURSOR_FILE_PATH": "",
                "FILE_PATH": "README.md",
            })
            r_sec = subprocess.run(
                [sys.executable, str(CHECK_POLICY), "--repo-root", str(root), "--format", "json"],
                env=env_secondary,
                capture_output=True,
                text=True,
                check=False,
            )
            self.assertEqual(r_sec.returncode, 1, r_sec.stdout + r_sec.stderr)
            self.assertEqual(json.loads(r_sec.stdout)["tool"], "edit_file")

    def test_14_check_policy_minimal_profile_enforces_task_contract_and_budgets(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            spans_dir = root / "spans"
            spans_dir.mkdir()
            trace_id = "1" * 32
            span_file = spans_dir / f"{trace_id}.jsonl"
            contract_path = root / "contract.json"
            contract_path.write_text(
                json.dumps({
                    "schema_version": "1.0",
                    "task_id": "cp-minimal",
                    "goal": "Minimal profile still enforces contract and spend rails",
                    "owns": ["src/**"],
                    "forbidden_paths": ["src/secrets/**"],
                    "required_checks": ["pytest"],
                    "acceptance_criteria": ["pass"],
                    "budgets": {"max_tool_calls": 2, "hitl_on_budget_warning": False},
                    "trace_id": trace_id,
                }),
                encoding="utf-8",
            )
            base_env = _clean_env({
                "AGENT_ACTIVE_ROLE": "backend-developer",
                "AGENT_HOOK_PROFILE": "minimal",
                "AGENT_TASK_CONTRACT_PATH": str(contract_path),
                "AGENT_TRACE_SPANS_DIR": str(spans_dir),
                "CURSOR_TOOL_NAME": "edit_file",
            })

            r_forb = subprocess.run(
                [sys.executable, str(CHECK_POLICY), "--repo-root", str(root), "--format", "json"],
                env={**base_env, "CURSOR_FILE_PATH": "src/secrets/key.pem"},
                capture_output=True,
                text=True,
                check=False,
            )
            self.assertEqual(r_forb.returncode, 1, r_forb.stdout)
            self.assertEqual(json.loads(r_forb.stdout)["owns_check"]["violation"], "forbidden_path")

            r_oos = subprocess.run(
                [sys.executable, str(CHECK_POLICY), "--repo-root", str(root), "--format", "json"],
                env={**base_env, "CURSOR_FILE_PATH": "README.md"},
                capture_output=True,
                text=True,
                check=False,
            )
            self.assertEqual(r_oos.returncode, 1, r_oos.stdout)

            r_ok = subprocess.run(
                [sys.executable, str(CHECK_POLICY), "--repo-root", str(root), "--format", "json"],
                env={**base_env, "CURSOR_FILE_PATH": "src/app.py"},
                capture_output=True,
                text=True,
                check=False,
            )
            self.assertEqual(r_ok.returncode, 0, r_ok.stdout)

            # Spend rail ceiling enforced under minimal profile
            span_file.write_text(
                "\n".join(
                    json.dumps({
                        "trace_id": trace_id,
                        "span_id": f"{i + 1:016x}",
                        "role": "backend-developer",
                        "operation": "edit_file",
                        "status": "ok",
                        "attributes": {"hook": "afterFileEdit"},
                    })
                    for i in range(2)
                ) + "\n",
                encoding="utf-8",
            )
            r_budget = subprocess.run(
                [sys.executable, str(CHECK_POLICY), "--repo-root", str(root), "--format", "json"],
                env={**base_env, "CURSOR_FILE_PATH": "src/app.py"},
                capture_output=True,
                text=True,
                check=False,
            )
            self.assertEqual(r_budget.returncode, 1, r_budget.stdout)

            # Explicitly disabling task-contract + spend-rails restores minimal pass
            r_dis = subprocess.run(
                [sys.executable, str(CHECK_POLICY), "--repo-root", str(root), "--format", "json"],
                env={**base_env, "CURSOR_FILE_PATH": "README.md", "AGENT_DISABLED_HOOKS": "task-contract,spend-rails"},
                capture_output=True,
                text=True,
                check=False,
            )
            self.assertEqual(r_dis.returncode, 0, r_dis.stdout)

    def test_15_finish_gate_empty_checks_mtime_staleness_and_read_file_masking(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            _init_temp_git_repo(root)
            trace_id = "2" * 32
            spans_dir = root / "spans"
            spans_dir.mkdir()
            contract_path = root / "contract.json"
            contract_path.write_text(
                json.dumps({
                    "schema_version": "1.0",
                    "task_id": "fg-empty-checks",
                    "goal": "Detect stealth disk edits even when required_checks is empty",
                    "owns": ["src/**"],
                    "required_checks": [],
                    "acceptance_criteria": ["tests pass"],
                    "budgets": {"max_tool_calls": 50},
                    "trace_id": trace_id,
                }),
                encoding="utf-8",
            )
            app_file = root / "src" / "app.py"
            now_utc = datetime.now(timezone.utc)
            t_edit = (now_utc - timedelta(seconds=20)).isoformat().replace("+00:00", "Z")
            t_pass = (now_utc - timedelta(seconds=10)).isoformat().replace("+00:00", "Z")
            t_read = (now_utc + timedelta(seconds=5)).isoformat().replace("+00:00", "Z")

            app_file.write_text("def value():\n    return 99\n", encoding="utf-8")
            span_file = spans_dir / f"{trace_id}.jsonl"
            span_file.write_text(
                "\n".join([
                    json.dumps({
                        "trace_id": trace_id,
                        "span_id": "1" * 16,
                        "role": "backend-developer",
                        "operation": "edit_file",
                        "start_time": t_edit,
                        "end_time": t_edit,
                        "status": "ok",
                        "attributes": {"hook": "afterFileEdit", "tool_name": "edit_file", "file_path": "src/app.py"},
                    }),
                    json.dumps({
                        "trace_id": trace_id,
                        "span_id": "2" * 16,
                        "role": "backend-developer",
                        "operation": "run_terminal_cmd",
                        "start_time": t_pass,
                        "end_time": t_pass,
                        "status": "ok",
                        "attributes": {"hook": "postToolUse", "command": "pytest -q", "exit_code": 0},
                    }),
                ]) + "\n",
                encoding="utf-8",
            )
            env = _clean_env({"AGENT_SPANS_DIR": str(spans_dir)})

            r_stale = subprocess.run(
                [sys.executable, str(FINISH_GATE), "--repo-root", str(root), "--contract", str(contract_path)],
                env=env,
                capture_output=True,
                text=True,
                check=False,
            )
            self.assertEqual(r_stale.returncode, 1, r_stale.stdout)
            self.assertEqual(json.loads(r_stale.stdout)["violations"][0]["type"], "stale_evidence")

            # Trailing read_file span updating span_file mtime must NOT mask stealth disk edit
            with span_file.open("a", encoding="utf-8") as fh:
                fh.write(json.dumps({
                    "trace_id": trace_id,
                    "span_id": "3" * 16,
                    "role": "backend-developer",
                    "operation": "read_file",
                    "start_time": t_read,
                    "end_time": t_read,
                    "status": "ok",
                    "attributes": {"hook": "postToolUse", "tool_name": "read_file", "file_path": "src/app.py"},
                }) + "\n")
            future_mtime = time.time() + 10.0
            os.utime(span_file, (future_mtime, future_mtime))

            r_masked = subprocess.run(
                [sys.executable, str(FINISH_GATE), "--repo-root", str(root), "--contract", str(contract_path)],
                env=env,
                capture_output=True,
                text=True,
                check=False,
            )
            self.assertEqual(r_masked.returncode, 1, r_masked.stdout)
            self.assertEqual(json.loads(r_masked.stdout)["violations"][0]["type"], "stale_evidence")

    def test_16_finish_gate_optional_only_checks_still_enforce_generic_verify(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            _init_temp_git_repo(root)
            trace_id = "3" * 32
            spans_dir = root / "spans"
            spans_dir.mkdir()
            contract_path = root / "contract.json"
            contract_path.write_text(
                json.dumps({
                    "schema_version": "1.0",
                    "task_id": "fg-optional-checks",
                    "goal": "Optional checks must not disable generic verification",
                    "owns": ["src/**"],
                    "required_checks": [{"name": "lint", "command_pattern": "ruff", "required": False}],
                    "acceptance_criteria": ["tests pass"],
                    "budgets": {"max_tool_calls": 50},
                    "trace_id": trace_id,
                }),
                encoding="utf-8",
            )
            (root / "src" / "app.py").write_text("def value():\n    return 5\n", encoding="utf-8")
            now_utc = datetime.now(timezone.utc)
            t_edit = (now_utc - timedelta(seconds=20)).isoformat().replace("+00:00", "Z")
            t_pass = (now_utc + timedelta(seconds=5)).isoformat().replace("+00:00", "Z")

            span_file = spans_dir / f"{trace_id}.jsonl"
            span_file.write_text(
                json.dumps({
                    "trace_id": trace_id,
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
            env = _clean_env({"AGENT_SPANS_DIR": str(spans_dir)})

            r_miss = subprocess.run(
                [sys.executable, str(FINISH_GATE), "--repo-root", str(root), "--contract", str(contract_path)],
                env=env,
                capture_output=True,
                text=True,
                check=False,
            )
            self.assertEqual(r_miss.returncode, 1, r_miss.stdout)
            self.assertEqual(json.loads(r_miss.stdout)["violations"][0]["type"], "missing_evidence")

            with span_file.open("a", encoding="utf-8") as fh:
                fh.write(json.dumps({
                    "trace_id": trace_id,
                    "span_id": "2" * 16,
                    "role": "backend-developer",
                    "operation": "run_terminal_cmd",
                    "start_time": t_pass,
                    "end_time": t_pass,
                    "status": "ok",
                    "attributes": {"hook": "postToolUse", "command": "pytest -q", "exit_code": 0},
                }) + "\n")
            r_ok = subprocess.run(
                [sys.executable, str(FINISH_GATE), "--repo-root", str(root), "--contract", str(contract_path)],
                env=env,
                capture_output=True,
                text=True,
                check=False,
            )
            self.assertEqual(r_ok.returncode, 0, r_ok.stdout)

    def test_17_finish_gate_git_mv_records_source_and_destination(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            _init_temp_git_repo(root)
            trace_id = "4" * 32
            spans_dir = root / "spans"
            spans_dir.mkdir()
            contract_path = root / "contract.json"
            contract_path.write_text(
                json.dumps({
                    "schema_version": "1.0",
                    "task_id": "fg-git-mv",
                    "goal": "Detect out-of-scope git mv source paths",
                    "owns": ["src/**"],
                    "forbidden_paths": ["src/secrets/**"],
                    "required_checks": ["pytest"],
                    "acceptance_criteria": ["pass"],
                    "budgets": {"max_tool_calls": 50},
                    "trace_id": trace_id,
                }),
                encoding="utf-8",
            )
            t_pass = (datetime.now(timezone.utc) + timedelta(seconds=5)).isoformat().replace("+00:00", "Z")
            span_file = spans_dir / f"{trace_id}.jsonl"
            span_file.write_text(
                json.dumps({
                    "trace_id": trace_id,
                    "span_id": "1" * 16,
                    "role": "backend-developer",
                    "operation": "run_terminal_cmd",
                    "start_time": t_pass,
                    "end_time": t_pass,
                    "status": "ok",
                    "attributes": {"hook": "postToolUse", "command": "pytest -q", "exit_code": 0},
                }) + "\n",
                encoding="utf-8",
            )

            subprocess.run(["git", "mv", "README.md", "src/README.md"], cwd=str(root), capture_output=True, check=True)
            r_mv = subprocess.run(
                [sys.executable, str(FINISH_GATE), "--repo-root", str(root), "--contract", str(contract_path)],
                env=_clean_env({"AGENT_SPANS_DIR": str(spans_dir)}),
                capture_output=True,
                text=True,
                check=False,
            )
            self.assertEqual(r_mv.returncode, 1, r_mv.stdout)
            violations = json.loads(r_mv.stdout)["violations"]
            self.assertTrue(any(v["type"] == "out_of_scope" and v["path"] == "README.md" for v in violations), violations)

    def test_18_finish_gate_mixed_timestamped_and_untimestamped_spans(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            _init_temp_git_repo(root)
            trace_id = "5" * 32
            spans_dir = root / "spans"
            spans_dir.mkdir()
            contract_path = root / "contract.json"
            contract_path.write_text(
                json.dumps({
                    "schema_version": "1.0",
                    "task_id": "fg-mixed-ts",
                    "goal": "Order mixed timestamped and untimestamped spans monotonically",
                    "owns": ["src/**"],
                    "required_checks": ["pytest"],
                    "acceptance_criteria": ["pass"],
                    "budgets": {"max_tool_calls": 50},
                    "trace_id": trace_id,
                }),
                encoding="utf-8",
            )
            (root / "src" / "app.py").write_text("def value():\n    return 6\n", encoding="utf-8")
            t_pass = (datetime.now(timezone.utc) + timedelta(seconds=5)).isoformat().replace("+00:00", "Z")
            span_file = spans_dir / f"{trace_id}.jsonl"
            env = _clean_env({"AGENT_SPANS_DIR": str(spans_dir)})

            # Untimestamped edit before timestamped pass -> pass
            span_file.write_text(
                "\n".join([
                    json.dumps({
                        "trace_id": trace_id,
                        "span_id": "1" * 16,
                        "role": "backend-developer",
                        "operation": "edit_file",
                        "status": "ok",
                        "attributes": {"hook": "afterFileEdit", "tool_name": "edit_file", "file_path": "src/app.py"},
                    }),
                    json.dumps({
                        "trace_id": trace_id,
                        "span_id": "2" * 16,
                        "role": "backend-developer",
                        "operation": "run_terminal_cmd",
                        "start_time": t_pass,
                        "end_time": t_pass,
                        "status": "ok",
                        "attributes": {"hook": "postToolUse", "command": "pytest -q", "exit_code": 0},
                    }),
                ]) + "\n",
                encoding="utf-8",
            )
            r_ok = subprocess.run(
                [sys.executable, str(FINISH_GATE), "--repo-root", str(root), "--contract", str(contract_path)],
                env=env,
                capture_output=True,
                text=True,
                check=False,
            )
            self.assertEqual(r_ok.returncode, 0, r_ok.stdout)

            # Trailing untimestamped failure after timestamped pass -> fail
            with span_file.open("a", encoding="utf-8") as fh:
                fh.write(json.dumps({
                    "trace_id": trace_id,
                    "span_id": "3" * 16,
                    "role": "backend-developer",
                    "operation": "run_terminal_cmd",
                    "status": "error",
                    "attributes": {"hook": "postToolUse", "command": "pytest -q", "exit_code": 1},
                }) + "\n")
            r_fail = subprocess.run(
                [sys.executable, str(FINISH_GATE), "--repo-root", str(root), "--contract", str(contract_path)],
                env=env,
                capture_output=True,
                text=True,
                check=False,
            )
            self.assertEqual(r_fail.returncode, 1, r_fail.stdout)
            self.assertEqual(json.loads(r_fail.stdout)["violations"][0]["type"], "failed_check")

    def test_19_task_contract_windows_case_and_symlink_escape(self) -> None:
        spec = importlib.util.spec_from_file_location("tc_mod_test", str(TASK_CONTRACT_CLI))
        assert spec is not None and spec.loader is not None
        tc_mod = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(tc_mod)

        contract = {
            "schema_version": "1.0",
            "task_id": "tc-win-symlink",
            "goal": "Test Windows case folding and symlink escape protection",
            "owns": ["**"],
            "forbidden_paths": ["src/secrets/**", ".env*"],
            "required_checks": ["pytest"],
            "acceptance_criteria": ["pass"],
            "budgets": {"max_tool_calls": 50},
        }
        if sys.platform == "win32":
            for bad_case in ("SRC/Secrets/key.pem", ".ENV", ".ENV.local"):
                res = tc_mod.check_path_ownership(contract, bad_case)
                self.assertFalse(res["allowed"], f"Expected forbidden_path rejection for {bad_case}")
                self.assertEqual(res["violation"], "forbidden_path")

        with tempfile.TemporaryDirectory() as tmp_repo, tempfile.TemporaryDirectory() as tmp_out:
            repo_root = Path(tmp_repo)
            outside = Path(tmp_out)
            (outside / "secret.txt").write_text("secret\n", encoding="utf-8")
            (repo_root / "src").mkdir()
            link_path = repo_root / "src" / "ext"
            created_link = False
            try:
                os.symlink(outside, link_path, target_is_directory=True)
                created_link = True
            except OSError:
                if sys.platform == "win32":
                    import _winapi
                    _winapi.CreateJunction(str(outside), str(link_path))
                    created_link = True
            try:
                if created_link:
                    norm, err = tc_mod.normalize_rel_path("src/ext/secret.txt", repo_root=repo_root)
                    self.assertIsNone(norm)
                    self.assertIsNotNone(err)
                    res = tc_mod.check_path_ownership(contract, "src/ext/secret.txt", repo_root=repo_root)
                    self.assertFalse(res["allowed"])
                    self.assertEqual(res["violation"], "invalid_or_escaping_path")
            finally:
                if link_path.exists() or link_path.is_symlink():
                    try:
                        link_path.unlink()
                    except OSError:
                        link_path.rmdir()

    def test_20_sandbox_exec_rejects_bare_windows_drive_letter(self) -> None:
        spec = importlib.util.spec_from_file_location("sb_mod_test", str(SANDBOX_EXEC))
        assert spec is not None and spec.loader is not None
        sb_mod = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(sb_mod)

        for drive_ws in ("D:", "C:", "d:"):
            with self.assertRaises(sb_mod.SandboxViolationError):
                sb_mod.validate_workspace_mount(drive_ws)
            res = subprocess.run(
                [sys.executable, str(SANDBOX_EXEC), "--dry-run", "--skip-policy-check", "--workspace", drive_ws, "--", "ls"],
                capture_output=True,
                text=True,
                check=False,
            )
            self.assertNotEqual(res.returncode, 0, f"Expected bare drive rejection for {drive_ws}")

    def test_21_sandbox_exec_rejects_drive_relative_and_win32_namespace_paths(self) -> None:
        spec = importlib.util.spec_from_file_location("sb_mod_test21", str(SANDBOX_EXEC))
        assert spec is not None and spec.loader is not None
        sb_mod = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(sb_mod)

        blocked_inputs = [
            "D:",
            "D:.",
            "D:..",
            "D:sub",
            "C:.",
            r"\\?\C:\Windows",
            r"\\?\C:\Windows\System32",
            r"\\?\C:\Users",
            r"\\.\C:\Windows",
            r"\\?\D:",
            r"\\?\D:.",
            r"\\?\D:\\",
            r"\\?\UNC\localhost\C$\Windows",
            r"\\?\UNC\localhost\C$\Windows\System32",
            r"\\?\UNC\localhost\C$\Users",
            r"\\?\UNC\localhost\C$\ProgramData",
            r"\\?\UNC\127.0.0.1\C$\Windows",
            r"\\localhost\C$\Windows",
            r"\\127.0.0.1\C$\Users",
            "//localhost/C$/Windows",
            r"\\?\GLOBALROOT\Device\HarddiskVolume1\Windows",
            r"\??\C:\Windows",
            r"\??\C:\Windows\System32",
            r"\??\C:\Users",
            r"\??\C:\ProgramData",
            r"\??\C:\Program Files",
            "/??/C:/Windows",
            "/?/C:/Windows",
            "/./C:/Windows",
            r"\.\C:\Windows",
            r"\??",
            "/??",
            "/?",
            "/.",
        ]
        for cand in blocked_inputs:
            with self.assertRaises(sb_mod.SandboxViolationError, msg=f"Expected rejection for {cand}"):
                sb_mod.validate_workspace_mount(cand)

        cli_nt = subprocess.run(
            [
                sys.executable,
                str(SANDBOX_EXEC),
                "--dry-run",
                "--skip-policy-check",
                "--format",
                "json",
                "--workspace",
                r"\??\C:\Windows",
                "--",
                "python",
                "-V",
            ],
            capture_output=True,
            text=True,
            check=False,
        )
        self.assertNotEqual(cli_nt.returncode, 0, cli_nt.stdout + cli_nt.stderr)

        if sys.platform == "win32":
            with tempfile.TemporaryDirectory() as tmp:
                work = Path(tmp) / "workspace"
                work.mkdir()
                prefixed = "\\\\?\\" + str(work.resolve())
                resolved = sb_mod.validate_workspace_mount(prefixed)
                self.assertIsNotNone(resolved)
                assert resolved is not None
                self.assertTrue(resolved.exists())

    def test_22_task_contract_rejects_drive_relative_and_handles_win32_namespaces(self) -> None:
        spec = importlib.util.spec_from_file_location("tc_mod_test22", str(TASK_CONTRACT_CLI))
        assert spec is not None and spec.loader is not None
        tc_mod = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(tc_mod)

        contract = {
            "schema_version": "1.0",
            "task_id": "tc-drive-rel",
            "goal": "Reject Windows drive-relative and device paths",
            "owns": ["**"],
            "forbidden_paths": ["src/secrets/**", ".env*"],
            "required_checks": ["pytest"],
            "acceptance_criteria": ["pass"],
            "budgets": {"max_tool_calls": 50},
        }
        with tempfile.TemporaryDirectory() as tmp, tempfile.TemporaryDirectory() as tmp_outside:
            repo_root = Path(tmp)
            outside_root = Path(tmp_outside)
            (outside_root / "evil.txt").write_text("outside\n", encoding="utf-8")
            (repo_root / "src" / "secrets").mkdir(parents=True)
            (repo_root / "src" / "secrets" / "key.pem").write_text("k\n", encoding="utf-8")
            (repo_root / "src" / "app.py").write_text("x = 1\n", encoding="utf-8")
            (repo_root / ".env").write_text("SECRET=1\n", encoding="utf-8")

            prev_cwd = os.getcwd()
            try:
                os.chdir(repo_root)
                for bad_rel in (
                    "C:src/secrets/key.pem",
                    "C:.env",
                    "C:foo.py",
                    "D:.",
                    "D:",
                    "./C:.env",
                    "./C:src/secrets/key.pem",
                    "a/../C:.env",
                ):
                    norm_none, err_none = tc_mod.normalize_rel_path(bad_rel, repo_root=None)
                    self.assertIsNone(norm_none)
                    self.assertEqual(err_none, "drive-relative path is not allowed")

                    norm_repo, err_repo = tc_mod.normalize_rel_path(bad_rel, repo_root=repo_root)
                    self.assertIsNone(norm_repo)
                    self.assertEqual(err_repo, "drive-relative path is not allowed")

                    own = tc_mod.check_path_ownership(contract, bad_rel, repo_root=repo_root)
                    self.assertFalse(own["allowed"], f"Expected rejection for {bad_rel}")
                    self.assertEqual(own["violation"], "invalid_or_escaping_path")
            finally:
                os.chdir(prev_cwd)

            for bad_ns in (r"\\.\C:\Windows", r"\\?\C:\Windows", r"\\?\C:foo.py"):
                norm_ns, err_ns = tc_mod.normalize_rel_path(bad_ns, repo_root=repo_root)
                self.assertIsNone(norm_ns)
                self.assertIsNotNone(err_ns)

            if sys.platform == "win32":
                ext_app = "\\\\?\\" + str((repo_root / "src" / "app.py").resolve())
                norm_app, err_app = tc_mod.normalize_rel_path(ext_app, repo_root=repo_root)
                self.assertIsNone(err_app)
                self.assertEqual(norm_app, "src/app.py")

                ext_env = "\\\\?\\" + str((repo_root / ".env").resolve())
                own_env = tc_mod.check_path_ownership(contract, ext_env, repo_root=repo_root)
                self.assertFalse(own_env["allowed"])
                self.assertEqual(own_env["violation"], "forbidden_path")

                ext_root = Path("\\\\?\\" + str(repo_root.resolve()))
                norm_from_ext_abs, err_ext_abs = tc_mod.normalize_rel_path(
                    str((repo_root / "src" / "app.py").resolve()), repo_root=ext_root
                )
                self.assertIsNone(err_ext_abs)
                self.assertEqual(norm_from_ext_abs, "src/app.py")

                norm_from_ext_ns, err_ext_ns = tc_mod.normalize_rel_path(ext_app, repo_root=ext_root)
                self.assertIsNone(err_ext_ns)
                self.assertEqual(norm_from_ext_ns, "src/app.py")

                own_ext_ok = tc_mod.check_path_ownership(contract, "src/app.py", repo_root=ext_root)
                self.assertTrue(own_ext_ok["allowed"], own_ext_ok)

                own_ext_forb = tc_mod.check_path_ownership(contract, ext_env, repo_root=ext_root)
                self.assertFalse(own_ext_forb["allowed"])
                self.assertEqual(own_ext_forb["violation"], "forbidden_path")

                ext_outside = "\\\\?\\" + str((outside_root / "evil.txt").resolve())
                own_ext_outside = tc_mod.check_path_ownership(contract, ext_outside, repo_root=ext_root)
                self.assertFalse(own_ext_outside["allowed"])
                self.assertEqual(own_ext_outside["violation"], "invalid_or_escaping_path")

    def test_23_finish_gate_untimestamped_pass_span_detects_post_span_disk_edit(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            _init_temp_git_repo(root)
            trace_id = "6" * 32
            spans_dir = root / "spans"
            spans_dir.mkdir()
            contract_path = root / "contract.json"
            contract_path.write_text(
                json.dumps({
                    "schema_version": "1.0",
                    "task_id": "fg-untimestamped-mtime",
                    "goal": "Detect disk edit newer than span file when passing span lacks timestamps",
                    "owns": ["src/**"],
                    "required_checks": ["pytest"],
                    "acceptance_criteria": ["pass"],
                    "budgets": {"max_tool_calls": 50},
                    "trace_id": trace_id,
                }),
                encoding="utf-8",
            )
            app_file = root / "src" / "app.py"
            app_file.write_text("def value():\n    return 10\n", encoding="utf-8")

            span_file = spans_dir / f"{trace_id}.jsonl"
            span_file.write_text(
                "\n".join([
                    json.dumps({
                        "trace_id": trace_id,
                        "span_id": "1" * 16,
                        "role": "backend-developer",
                        "operation": "edit_file",
                        "status": "ok",
                        "attributes": {"hook": "afterFileEdit", "tool_name": "edit_file", "file_path": "src/app.py"},
                    }),
                    json.dumps({
                        "trace_id": trace_id,
                        "span_id": "2" * 16,
                        "role": "backend-developer",
                        "operation": "run_terminal_cmd",
                        "status": "ok",
                        "attributes": {"hook": "postToolUse", "command": "pytest -q", "exit_code": 0},
                    }),
                ]) + "\n",
                encoding="utf-8",
            )
            env = _clean_env({"AGENT_SPANS_DIR": str(spans_dir)})

            # Passing span file newer than disk edit -> pass
            r_fresh = subprocess.run(
                [sys.executable, str(FINISH_GATE), "--repo-root", str(root), "--contract", str(contract_path)],
                env=env,
                capture_output=True,
                text=True,
                check=False,
            )
            self.assertEqual(r_fresh.returncode, 0, r_fresh.stdout)

            # Backdate span file 20s and write new disk edit -> stale_evidence
            past_mtime = time.time() - 20.0
            os.utime(span_file, (past_mtime, past_mtime))
            app_file.write_text("def value():\n    return 11\n", encoding="utf-8")

            r_stale = subprocess.run(
                [sys.executable, str(FINISH_GATE), "--repo-root", str(root), "--contract", str(contract_path)],
                env=env,
                capture_output=True,
                text=True,
                check=False,
            )
            self.assertEqual(r_stale.returncode, 1, r_stale.stdout)
            self.assertEqual(json.loads(r_stale.stdout)["violations"][0]["type"], "stale_evidence")

    def test_24_finish_gate_and_check_policy_extended_win32_repo_root(self) -> None:
        if sys.platform != "win32":
            self.skipTest("Win32 extended-length prefix test only applies on Windows")

        spec = importlib.util.spec_from_file_location("fg_mod_test24", str(FINISH_GATE))
        assert spec is not None and spec.loader is not None
        fg_mod = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(fg_mod)

        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            _init_temp_git_repo(root)
            trace_id = "7" * 32
            (root / ".agent").mkdir()
            contract_path = root / ".agent" / "task-contract.json"
            contract_path.write_text(
                json.dumps({
                    "schema_version": "1.0",
                    "task_id": "fg-win32-ext-root",
                    "goal": "Normalize Win32 extended-length repo_root consistently",
                    "owns": ["src/**"],
                    "forbidden_paths": ["src/secrets/**"],
                    "required_checks": ["pytest"],
                    "acceptance_criteria": ["pass"],
                    "budgets": {"max_tool_calls": 50},
                    "trace_id": trace_id,
                }),
                encoding="utf-8",
            )
            (root / "src" / "app.py").write_text("def value():\n    return 42\n", encoding="utf-8")
            now_utc = datetime.now(timezone.utc)
            t_edit = (now_utc - timedelta(seconds=20)).isoformat().replace("+00:00", "Z")
            t_pass = (now_utc + timedelta(seconds=5)).isoformat().replace("+00:00", "Z")

            spans_file = root / "spans.jsonl"
            spans_file.write_text(
                "\n".join([
                    json.dumps({
                        "trace_id": trace_id,
                        "span_id": "1" * 16,
                        "role": "backend-developer",
                        "operation": "edit_file",
                        "start_time": t_edit,
                        "end_time": t_edit,
                        "status": "ok",
                        "attributes": {"hook": "afterFileEdit", "tool_name": "edit_file", "file_path": "src/app.py"},
                    }),
                    json.dumps({
                        "trace_id": trace_id,
                        "span_id": "2" * 16,
                        "role": "backend-developer",
                        "operation": "run_terminal_cmd",
                        "start_time": t_pass,
                        "end_time": t_pass,
                        "status": "ok",
                        "attributes": {"hook": "postToolUse", "command": "pytest -q", "exit_code": 0},
                    }),
                ]) + "\n",
                encoding="utf-8",
            )

            ext_root = Path("\\\\?\\" + str(root.resolve()))
            rc, res = fg_mod.evaluate_finish_gate(
                contract_arg=contract_path,
                spans_file_arg=spans_file,
                repo_root=ext_root,
            )
            self.assertEqual(rc, 0, res)
            self.assertTrue(res["passed"], res)
            self.assertEqual(res["violations"], [])

            r_cli = subprocess.run(
                [
                    sys.executable,
                    str(FINISH_GATE),
                    "--repo-root",
                    str(ext_root),
                    "--spans-file",
                    str(spans_file),
                ],
                env=_clean_env(),
                capture_output=True,
                text=True,
                check=False,
            )
            self.assertEqual(r_cli.returncode, 0, r_cli.stdout + r_cli.stderr)

            r_cp_ok = subprocess.run(
                [sys.executable, str(CHECK_POLICY), "--repo-root", str(ext_root), "--format", "json"],
                env=_clean_env({
                    "AGENT_ACTIVE_ROLE": "backend-developer",
                    "CURSOR_TOOL_NAME": "edit_file",
                    "CURSOR_FILE_PATH": "src/app.py",
                }),
                capture_output=True,
                text=True,
                check=False,
            )
            self.assertEqual(r_cp_ok.returncode, 0, r_cp_ok.stdout + r_cp_ok.stderr)

            r_cp_oos = subprocess.run(
                [sys.executable, str(CHECK_POLICY), "--repo-root", str(ext_root), "--format", "json"],
                env=_clean_env({
                    "AGENT_ACTIVE_ROLE": "backend-developer",
                    "CURSOR_TOOL_NAME": "edit_file",
                    "CURSOR_FILE_PATH": "README.md",
                }),
                capture_output=True,
                text=True,
                check=False,
            )
            self.assertEqual(r_cp_oos.returncode, 1, r_cp_oos.stdout + r_cp_oos.stderr)
            self.assertEqual(json.loads(r_cp_oos.stdout)["owns_check"]["violation"], "owns_violation")

    def test_25_sandbox_exec_blocks_shell_wrappers_windows_shells_keys_and_image_flags(self) -> None:
        spec = importlib.util.spec_from_file_location("sb_adv_mod", str(SANDBOX_EXEC))
        assert spec is not None and spec.loader is not None
        sb_mod = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(sb_mod)

        for bad_cmd in (
            ["bash", "-o", "errexit", "-c", "id"],
            ["bash", "--norc", "--noprofile", "-c", "id"],
            ["env", "bash", "-c", "id"],
            ["env", "-i", "FOO=1", "sh", "-c", "id"],
            ["timeout", "10", "bash", "-ec", "id"],
            ["bash", "-ec", "id"],
            ["cmd", "/c", "whoami"],
            ["cmd.exe", "/c", "whoami"],
            ["powershell", "-Command", "whoami"],
            ["pwsh.exe", "-EncodedCommand", "SQBkAA=="],
            ["env", "eval", "ls"],
        ):
            with self.assertRaises(sb_mod.SandboxViolationError, msg=f"Expected rejection for {bad_cmd}"):
                sb_mod.validate_command_tokens(bad_cmd)

        self.assertEqual(sb_mod.validate_command_tokens(["env", "APP=1", "pytest", "-q"]), ["env", "APP=1", "pytest", "-q"])
        self.assertEqual(sb_mod.validate_command_tokens(["bash", "--", "-c"]), ["bash", "--", "-c"])

        for bad_env in ("OPENAI_KEY=sk-123", "ANTHROPIC_KEY=abc"):
            with self.assertRaises(sb_mod.SandboxViolationError, msg=f"Expected env rejection for {bad_env}"):
                sb_mod.validate_env_pairs([bad_env])
        self.assertEqual(sb_mod.validate_env_pairs(["SORT_ORDER=asc"]), {"SORT_ORDER": "asc"})

        for bad_img in ("--privileged", "-v /:/host", "python:3.12 -v"):
            with self.assertRaises(sb_mod.SandboxViolationError, msg=f"Expected image rejection for {bad_img}"):
                sb_mod.build_docker_argv(["python", "-V"], image=bad_img)

    def test_26_check_policy_config_protection_covers_all_mutating_tools(self) -> None:
        for tool in ("edit", "multiedit", "replace_file_content", "multi_replace_file_content", "write_to_file", "fs_write_file"):
            for target_path in ("sub/.eslintrc.json", r"sub\.eslintrc.json"):
                res = subprocess.run(
                    [sys.executable, str(CHECK_POLICY), "--format", "json"],
                    env=_clean_env({
                        "AGENT_ACTIVE_ROLE": "backend-developer",
                        "CURSOR_TOOL_NAME": tool,
                        "CURSOR_FILE_PATH": target_path,
                    }),
                    capture_output=True,
                    text=True,
                    check=False,
                )
                self.assertEqual(res.returncode, 1, f"Expected config-protection deny for {tool} ({target_path}): {res.stdout}")

    def test_27_task_contract_malformed_glob_bracket_does_not_crash(self) -> None:
        spec = importlib.util.spec_from_file_location("tc_adv_mod", str(TASK_CONTRACT_CLI))
        assert spec is not None and spec.loader is not None
        tc_mod = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(tc_mod)

        for pat in ("src/[z-a].py", "src/[].py", "src/[!].py", "src/[unclosed.py"):
            res = tc_mod.check_path_ownership({"owns": [pat]}, "src/app.py")
            self.assertIsInstance(res["allowed"], bool)
            self.assertFalse(res["allowed"])
            literal = tc_mod.check_path_ownership({"owns": [pat]}, pat)
            self.assertTrue(literal["allowed"], literal)

    def test_28_finish_gate_parse_iso_ts_normalizes_naive_to_utc(self) -> None:
        spec = importlib.util.spec_from_file_location("fg_adv_mod", str(FINISH_GATE))
        assert spec is not None and spec.loader is not None
        fg_mod = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(fg_mod)

        ts_naive = fg_mod.parse_iso_ts("2026-12-03T10:01:00")
        ts_utc_earlier = fg_mod.parse_iso_ts("2026-12-03T10:00:00Z")
        ts_utc_exact = fg_mod.parse_iso_ts("2026-12-03T10:01:00Z")
        assert ts_naive is not None and ts_utc_earlier is not None and ts_utc_exact is not None
        self.assertGreater(ts_naive, ts_utc_earlier)
        self.assertEqual(ts_naive, ts_utc_exact)

    def test_29_check_policy_enforces_contract_without_boundaries_and_counts_reasoning_tokens(self) -> None:
        spec = importlib.util.spec_from_file_location("cp_adv_mod", str(CHECK_POLICY))
        assert spec is not None and spec.loader is not None
        cp_mod = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(cp_mod)

        metrics = cp_mod._compute_trace_metrics([{
            "trace_id": "a" * 32,
            "span_id": "1" * 16,
            "role": "backend-developer",
            "operation": "edit_file",
            "status": "ok",
            "attributes": {"input_tokens": 100, "output_tokens": 50, "reasoning_tokens": 200},
        }])
        self.assertEqual(metrics["total_tokens"], 350)

        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            fake_pack = root / "empty_pack"
            fake_pack.mkdir()
            (root / ".agent").mkdir()
            contract_path = root / ".agent" / "task-contract.json"
            contract_path.write_text(
                json.dumps({
                    "schema_version": "1.0",
                    "task_id": "no-boundaries",
                    "goal": "Enforce TaskContract even if boundaries file absent",
                    "owns": ["src/**"],
                    "forbidden_paths": [".env*"],
                    "required_checks": ["pytest"],
                    "acceptance_criteria": ["pass"],
                    "budgets": {"max_tokens": 300},
                }),
                encoding="utf-8",
            )
            env_forb = _clean_env({
                "AGENT_SKILLS_ROOT": str(fake_pack),
                "AGENT_ACTIVE_ROLE": "backend-developer",
                "CURSOR_TOOL_NAME": "edit_file",
                "CURSOR_FILE_PATH": ".env",
            })
            r_forb = subprocess.run(
                [sys.executable, str(CHECK_POLICY), "--repo-root", str(root), "--format", "json"],
                env=env_forb,
                capture_output=True,
                text=True,
                check=False,
            )
            self.assertEqual(r_forb.returncode, 1, r_forb.stdout + r_forb.stderr)
            self.assertEqual(json.loads(r_forb.stdout)["owns_check"]["violation"], "forbidden_path")

            env_ok = _clean_env({
                "AGENT_SKILLS_ROOT": str(fake_pack),
                "AGENT_ACTIVE_ROLE": "backend-developer",
                "CURSOR_TOOL_NAME": "edit_file",
                "CURSOR_FILE_PATH": "src/app.py",
            })
            r_ok = subprocess.run(
                [sys.executable, str(CHECK_POLICY), "--repo-root", str(root), "--format", "json"],
                env=env_ok,
                capture_output=True,
                text=True,
                check=False,
            )
            self.assertEqual(r_ok.returncode, 0, r_ok.stdout + r_ok.stderr)

    def test_30_sandbox_exec_rejects_env_split_string_ps_abbreviations_and_attached_cmd(self) -> None:
        spec = importlib.util.spec_from_file_location("sb_r4_mod", str(SANDBOX_EXEC))
        assert spec is not None and spec.loader is not None
        sb_mod = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(sb_mod)

        blocked_cmds = (
            ["env", "-S", "bash -c id", "echo"],
            ["env", "--split-string", "bash -c id", "echo"],
            ["env", "--split-string=bash -c id", "echo"],
            ["env", "-Sbash -c id", "echo"],
            ["env", "-iS", "bash -c id", "echo"],
            ["powershell", "-e", "dwBoAG8AYQBtAGkA"],
            ["powershell", "-ec", "dwBoAG8AYQBtAGkA"],
            ["powershell", "/e", "dwBoAG8AYQBtAGkA"],
            ["powershell.exe", "-NoProfile", "/ec", "dwBoAG8AYQBtAGkA"],
            ["powershell", "/en", "dwBoAG8AYQBtAGkA"],
            ["powershell", "/EncodedCommand", "dwBoAG8AYQBtAGkA"],
            ["powershell.exe", "-en", "dwBoAG8AYQBtAGkA"],
            ["pwsh", "-NoP", "-NonI", "-E", "dwBoAG8AYQBtAGkA"],
            ["pwsh.exe", "-enc:dwBoAG8AYQBtAGkA"],
            ["pwsh", "-encodedcommand=dwBoAG8AYQBtAGkA"],
            ["powershell", "-c", "whoami"],
            ["powershell", "-co", "whoami"],
            ["powershell.exe", "-NoProfile", "/co", "whoami"],
            ["powershell", "/Command", "whoami"],
            ["powershell", "-NoProfile", "--", "-Command", "whoami"],
            ["powershell", "-NoProfile", "--", "-ec", "dwBoAG8AYQBtAGkA"],
            ["pwsh", "-com:whoami"],
            ["powershell.exe", "-command=whoami"],
            ["cmd", "/cecho", "hi"],
            ["cmd.exe", "/cwhoami"],
            ["cmd", "/kdir"],
            ["cmd.exe", "/C:echo"],
            ["cmd", "/r", "echo", "hi"],
            ["cmd", "-r", "echo", "hi"],
            ["cmd", "/recho", "hi"],
            ["cmd.exe", "/q/cecho", "hi"],
            ["cmd.exe", "/d/cecho", "hi"],
            ["cmd.exe", "/s/cecho", "hi"],
            ["cmd.exe", "/a/cecho", "hi"],
            ["cmd.exe", "/v:on/cecho", "hi"],
            ["cmd.exe", "/q/recho", "hi"],
            ["cmd", "--", "/cecho"],
            ["cmd.exe", "--", "/r", "echo", "hi"],
        )
        for bad_cmd in blocked_cmds:
            with self.assertRaises(sb_mod.SandboxViolationError, msg=f"Expected rejection for {bad_cmd}"):
                sb_mod.validate_command_tokens(bad_cmd)

        allowed_cmds = (
            ["powershell", "-NoProfile", "-NonInteractive", "-Version"],
            ["pwsh", "-Help"],
            ["pwsh", "-NoProfile", "-File", "scripts/check.ps1"],
            ["powershell", "-NoProfile", "-ExecutionPolicy", "Bypass", "-File", "scripts/check.ps1"],
            ["env", "-u", "MY_VAR", "pytest", "-q"],
            ["cmd", "/q", "/d"],
            ["cmd.exe", "/v:on", "/d"],
        )
        for ok_cmd in allowed_cmds:
            self.assertEqual(sb_mod.validate_command_tokens(ok_cmd), ok_cmd)

    def test_31_finish_gate_blocks_subsecond_24h_untimestamped_masking_and_post_pass_deletion(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            _init_temp_git_repo(root)
            trace_id = "8" * 32
            spans_dir = root / "spans"
            spans_dir.mkdir()
            contract_path = root / "contract.json"
            contract_path.write_text(
                json.dumps({
                    "schema_version": "1.0",
                    "task_id": "fg-probe2-adv",
                    "goal": "Reject sub-second stealth edits, >24h trailing-span masking, untimestamped masking, and post-pass deletions",
                    "owns": ["src/**"],
                    "required_checks": ["pytest"],
                    "acceptance_criteria": ["pass"],
                    "budgets": {"max_tool_calls": 50},
                    "trace_id": trace_id,
                }),
                encoding="utf-8",
            )
            app_file = root / "src" / "app.py"
            span_file = spans_dir / f"{trace_id}.jsonl"
            env = _clean_env({"AGENT_SPANS_DIR": str(spans_dir)})

            # 2a. Sub-second edit (+0.3s after microsecond-precision pass_ts) -> stale_evidence
            base_ts = time.time() - 5.0
            pass_iso = datetime.fromtimestamp(base_ts, tz=timezone.utc).isoformat()
            app_file.write_text("def value():\n    return 201\n", encoding="utf-8")
            os.utime(app_file, (base_ts + 0.3, base_ts + 0.3))
            span_file.write_text(
                json.dumps({
                    "trace_id": trace_id,
                    "span_id": "1" * 16,
                    "role": "backend-developer",
                    "operation": "run_terminal_cmd",
                    "start_time": pass_iso,
                    "end_time": pass_iso,
                    "status": "ok",
                    "attributes": {"hook": "postToolUse", "command": "pytest -q", "exit_code": 0},
                }) + "\n",
                encoding="utf-8",
            )
            r_subsec = subprocess.run(
                [sys.executable, str(FINISH_GATE), "--repo-root", str(root), "--contract", str(contract_path)],
                env=env,
                capture_output=True,
                text=True,
                check=False,
            )
            self.assertEqual(r_subsec.returncode, 1, r_subsec.stdout)
            self.assertEqual(json.loads(r_subsec.stdout)["violations"][0]["type"], "stale_evidence")

            # 2b. pass_ts > 24h old + disk edit + trailing read_file span -> stale_evidence
            old_ts = time.time() - (2 * 86400)
            old_iso = datetime.fromtimestamp(old_ts, tz=timezone.utc).isoformat()
            read_iso = datetime.now(timezone.utc).isoformat()
            app_file.write_text("def value():\n    return 202\n", encoding="utf-8")
            span_file.write_text(
                "\n".join([
                    json.dumps({
                        "trace_id": trace_id,
                        "span_id": "2" * 16,
                        "role": "backend-developer",
                        "operation": "run_terminal_cmd",
                        "start_time": old_iso,
                        "end_time": old_iso,
                        "status": "ok",
                        "attributes": {"hook": "postToolUse", "command": "pytest -q", "exit_code": 0},
                    }),
                    json.dumps({
                        "trace_id": trace_id,
                        "span_id": "3" * 16,
                        "role": "backend-developer",
                        "operation": "read_file",
                        "start_time": read_iso,
                        "end_time": read_iso,
                        "status": "ok",
                        "attributes": {"hook": "postToolUse", "tool_name": "read_file", "file_path": "src/app.py"},
                    }),
                ]) + "\n",
                encoding="utf-8",
            )
            r_24h = subprocess.run(
                [sys.executable, str(FINISH_GATE), "--repo-root", str(root), "--contract", str(contract_path)],
                env=env,
                capture_output=True,
                text=True,
                check=False,
            )
            self.assertEqual(r_24h.returncode, 1, r_24h.stdout)
            self.assertEqual(json.loads(r_24h.stdout)["violations"][0]["type"], "stale_evidence")

            # 2c. Untimestamped pass + disk edit + trailing read_file span updating span_file mtime -> stale_evidence
            app_file.write_text("def value():\n    return 203\n", encoding="utf-8")
            span_file.write_text(
                "\n".join([
                    json.dumps({
                        "trace_id": trace_id,
                        "span_id": "4" * 16,
                        "role": "backend-developer",
                        "operation": "run_terminal_cmd",
                        "status": "ok",
                        "attributes": {"hook": "postToolUse", "command": "pytest -q", "exit_code": 0},
                    }),
                    json.dumps({
                        "trace_id": trace_id,
                        "span_id": "5" * 16,
                        "role": "backend-developer",
                        "operation": "read_file",
                        "status": "ok",
                        "attributes": {"hook": "postToolUse", "tool_name": "read_file", "file_path": "src/app.py"},
                    }),
                ]) + "\n",
                encoding="utf-8",
            )
            future_mtime = time.time() + 10.0
            os.utime(span_file, (future_mtime, future_mtime))
            r_unt = subprocess.run(
                [sys.executable, str(FINISH_GATE), "--repo-root", str(root), "--contract", str(contract_path)],
                env=env,
                capture_output=True,
                text=True,
                check=False,
            )
            self.assertEqual(r_unt.returncode, 1, r_unt.stdout)
            self.assertEqual(json.loads(r_unt.stdout)["violations"][0]["type"], "stale_evidence")

            # 2d. Post-pass tracked-file deletion on disk without prior delete span -> stale_evidence
            future_pass_iso = (datetime.now(timezone.utc) + timedelta(seconds=10)).isoformat()
            span_file.write_text(
                json.dumps({
                    "trace_id": trace_id,
                    "span_id": "6" * 16,
                    "role": "backend-developer",
                    "operation": "run_terminal_cmd",
                    "start_time": future_pass_iso,
                    "end_time": future_pass_iso,
                    "status": "ok",
                    "attributes": {"hook": "postToolUse", "command": "pytest -q", "exit_code": 0},
                }) + "\n",
                encoding="utf-8",
            )
            app_file.unlink()
            r_del = subprocess.run(
                [sys.executable, str(FINISH_GATE), "--repo-root", str(root), "--contract", str(contract_path)],
                env=env,
                capture_output=True,
                text=True,
                check=False,
            )
            self.assertEqual(r_del.returncode, 1, r_del.stdout)
            self.assertIn(json.loads(r_del.stdout)["violations"][0]["type"], {"stale_evidence", "missing_evidence"})

            # Pre-verify legitimate delete_file span before pass -> allowed
            t_del = (datetime.now(timezone.utc) - timedelta(seconds=5)).isoformat()
            span_file.write_text(
                "\n".join([
                    json.dumps({
                        "trace_id": trace_id,
                        "span_id": "7" * 16,
                        "role": "backend-developer",
                        "operation": "delete_file",
                        "start_time": t_del,
                        "end_time": t_del,
                        "status": "ok",
                        "attributes": {"hook": "postToolUse", "tool_name": "delete_file", "file_path": "src/app.py"},
                    }),
                    json.dumps({
                        "trace_id": trace_id,
                        "span_id": "8" * 16,
                        "role": "backend-developer",
                        "operation": "run_terminal_cmd",
                        "start_time": future_pass_iso,
                        "end_time": future_pass_iso,
                        "status": "ok",
                        "attributes": {"hook": "postToolUse", "command": "pytest -q", "exit_code": 0},
                    }),
                ]) + "\n",
                encoding="utf-8",
            )
            r_del_ok = subprocess.run(
                [sys.executable, str(FINISH_GATE), "--repo-root", str(root), "--contract", str(contract_path)],
                env=env,
                capture_output=True,
                text=True,
                check=False,
            )
            self.assertEqual(r_del_ok.returncode, 0, r_del_ok.stdout)

            # 2e. Unrelated/substring/chained/dry-run delete commands before pass must NOT authorize src/app.py deletion
            for bad_del_cmd in (
                "rm temp_app.py",
                "rm src/app.py.bak",
                "rm other/app.py",
                "rm -f temp.py && echo src/app.py",
                "git rm --dry-run src/app.py",
                "git rm -n src/app.py",
                "git rm -rn src/app.py",
                "Remove-Item src/app.py -WhatIf",
                "Remove-Item src/app.py -wi",
                "Remove-Item src/app.py -wh",
                "Remove-Item src/app.py -wi:$true",
            ):
                span_file.write_text(
                    "\n".join([
                        json.dumps({
                            "trace_id": trace_id,
                            "span_id": "9" * 16,
                            "role": "backend-developer",
                            "operation": "run_terminal_cmd",
                            "start_time": t_del,
                            "end_time": t_del,
                            "status": "ok",
                            "attributes": {"hook": "postToolUse", "command": bad_del_cmd, "exit_code": 0},
                        }),
                        json.dumps({
                            "trace_id": trace_id,
                            "span_id": "a" * 16,
                            "role": "backend-developer",
                            "operation": "run_terminal_cmd",
                            "start_time": future_pass_iso,
                            "end_time": future_pass_iso,
                            "status": "ok",
                            "attributes": {"hook": "postToolUse", "command": "pytest -q", "exit_code": 0},
                        }),
                    ]) + "\n",
                    encoding="utf-8",
                )
                r_bad_cmd = subprocess.run(
                    [sys.executable, str(FINISH_GATE), "--repo-root", str(root), "--contract", str(contract_path)],
                    env=env,
                    capture_output=True,
                    text=True,
                    check=False,
                )
                self.assertEqual(r_bad_cmd.returncode, 1, f"{bad_del_cmd}: {r_bad_cmd.stdout}")
                self.assertEqual(json.loads(r_bad_cmd.stdout)["violations"][0]["type"], "stale_evidence")

            # 2f. Failed rm or failed delete_file span before pass must NOT authorize deletion
            for failed_del_span in (
                {
                    "trace_id": trace_id,
                    "span_id": "b" * 16,
                    "role": "backend-developer",
                    "operation": "run_terminal_cmd",
                    "start_time": t_del,
                    "end_time": t_del,
                    "status": "error",
                    "attributes": {"hook": "postToolUse", "command": "rm src/app.py", "exit_code": 1},
                },
                {
                    "trace_id": trace_id,
                    "span_id": "c" * 16,
                    "role": "backend-developer",
                    "operation": "delete_file",
                    "start_time": t_del,
                    "end_time": t_del,
                    "status": "error",
                    "attributes": {"hook": "postToolUse", "tool_name": "delete_file", "file_path": "src/app.py", "exit_code": 1},
                },
            ):
                span_file.write_text(
                    "\n".join([
                        json.dumps(failed_del_span),
                        json.dumps({
                            "trace_id": trace_id,
                            "span_id": "d" * 16,
                            "role": "backend-developer",
                            "operation": "run_terminal_cmd",
                            "start_time": future_pass_iso,
                            "end_time": future_pass_iso,
                            "status": "ok",
                            "attributes": {"hook": "postToolUse", "command": "pytest -q", "exit_code": 0},
                        }),
                    ]) + "\n",
                    encoding="utf-8",
                )
                r_fail_del = subprocess.run(
                    [sys.executable, str(FINISH_GATE), "--repo-root", str(root), "--contract", str(contract_path)],
                    env=env,
                    capture_output=True,
                    text=True,
                    check=False,
                )
                self.assertEqual(r_fail_del.returncode, 1, r_fail_del.stdout)
                self.assertEqual(json.loads(r_fail_del.stdout)["violations"][0]["type"], "stale_evidence")

            # 2g. Successful rm src/app.py before pass -> allowed
            span_file.write_text(
                "\n".join([
                    json.dumps({
                        "trace_id": trace_id,
                        "span_id": "e" * 16,
                        "role": "backend-developer",
                        "operation": "run_terminal_cmd",
                        "start_time": t_del,
                        "end_time": t_del,
                        "status": "ok",
                        "attributes": {"hook": "postToolUse", "command": "rm src/app.py", "exit_code": 0},
                    }),
                    json.dumps({
                        "trace_id": trace_id,
                        "span_id": "f" * 16,
                        "role": "backend-developer",
                        "operation": "run_terminal_cmd",
                        "start_time": future_pass_iso,
                        "end_time": future_pass_iso,
                        "status": "ok",
                        "attributes": {"hook": "postToolUse", "command": "pytest -q", "exit_code": 0},
                    }),
                ]) + "\n",
                encoding="utf-8",
            )
            r_rm_ok = subprocess.run(
                [sys.executable, str(FINISH_GATE), "--repo-root", str(root), "--contract", str(contract_path)],
                env=env,
                capture_output=True,
                text=True,
                check=False,
            )
            self.assertEqual(r_rm_ok.returncode, 0, r_rm_ok.stdout)
            self.assertTrue(json.loads(r_rm_ok.stdout)["passed"])

    def test_32_sandbox_exec_rejects_powershell_unicode_dashes(self) -> None:
        spec = importlib.util.spec_from_file_location("sb_r6_mod", str(SANDBOX_EXEC))
        assert spec is not None and spec.loader is not None
        sb_mod = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(sb_mod)

        b64 = "dwBoAG8AYQBtAGkA"
        blocked_cmds = (
            ["powershell", "\u2013ec", b64],
            ["powershell.exe", "-NoProfile", "\u2013ec", b64],
            ["powershell", "\u2013e", b64],
            ["powershell", "\u2013c", "whoami"],
            ["powershell.exe", "\u2013Command", "whoami"],
            ["powershell", "\u2014ec", b64],
            ["powershell.exe", "\u2014e", b64],
            ["powershell", "\u2014c", "whoami"],
            ["powershell", "\u2014Command", "whoami"],
            ["pwsh", "\u2015e", b64],
            ["pwsh.exe", "\u2015ec", b64],
            ["pwsh", "\u2015c", "whoami"],
            ["pwsh", "\u2015Command", "whoami"],
            ["powershell.exe", "\u2212ec", b64],
            ["powershell", "\u2010ec", b64],
            ["powershell", "\u2011ec", b64],
            ["powershell", "\u2012ec", b64],
            ["powershell", "-\u2013command", "whoami"],
            ["powershell.exe", "\u2013\u2013encodedcommand", b64],
            ["powershell.exe", "-NoProfile", "--", "\u2013ec", b64],
            ["pwsh", "\u2013ec:" + b64],
            ["pwsh.exe", "\u2014Command=whoami"],
        )
        for bad_cmd in blocked_cmds:
            with self.assertRaises(sb_mod.SandboxViolationError, msg=f"Expected rejection for {bad_cmd!r}"):
                sb_mod.validate_command_tokens(bad_cmd)

        allowed_cmd = ["powershell", "\u2013NoProfile", "-File", "scripts/check.ps1"]
        self.assertEqual(sb_mod.validate_command_tokens(allowed_cmd), allowed_cmd)


if __name__ == "__main__":
    unittest.main()
