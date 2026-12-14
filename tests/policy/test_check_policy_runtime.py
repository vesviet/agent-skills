"""Runtime policy hook enforcement, spend rails, and config protection suite."""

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

class TestCheckPolicyRuntime(unittest.TestCase):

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


if __name__ == "__main__":
    unittest.main()
