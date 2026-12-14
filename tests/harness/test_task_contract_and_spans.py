"""TaskContract CLI and trace span schema verification suite."""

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

class TestTaskContractAndSpans(unittest.TestCase):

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


if __name__ == "__main__":
    unittest.main()
