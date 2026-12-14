"""Finish-gate verification evidence and staleness suite."""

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

_TESTS_DIR = Path(__file__).resolve().parent.parent
if str(_TESTS_DIR) not in sys.path:
    sys.path.insert(0, str(_TESTS_DIR))

from _runtime_gate_helpers import (  # noqa: F401
    CHECK_POLICY,
    Draft202012Validator,
    FINISH_GATE,
    HOOKS_DIR,
    LOG_TRACE_SPAN,
    REPO_ROOT,
    SANDBOX_EXEC,
    SCRIPTS_DIR,
    TASK_CONTRACT_CLI,
    TASK_CONTRACT_SCHEMA,
    TRACE_SPAN_SCHEMA,
    _clean_env,
    _init_temp_git_repo,
)

class TestFinishGate(unittest.TestCase):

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


if __name__ == "__main__":
    unittest.main()
