"""Sandbox command validation and shell bypass defense suite."""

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

class TestSandboxExec(unittest.TestCase):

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
