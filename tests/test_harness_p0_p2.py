#!/usr/bin/env python3
"""Automated Challenge Suite for P0-P2 Harness Engineering Upgrades (agent-skills).

Verifies:
1. Workspace AGENTS.md catalog/version sync (`validate-version-sync.py`).
2. Live `.cursor/hooks.json` parity (`session-start.py`, `check-policy.py`,
   `suggest-compact.py`, `log-trace-span.py`, `beforeReadFile`, `AGENT_HOOK_PROFILE`).
3. OWASP ASI05 Tier-2 hardened container wrapper (`sandbox-exec.py`) self-test,
   dry-run JSON emission, and adversarial rejections (`bash -c`, `docker.sock`, secrets).
4. Behavioral pressure-scenario harness (`run-pressure-evals.py`) self-test, 26-scenario
   validation, and deterministic replay ASR/Pass@k grading.
"""

from __future__ import annotations

import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

REPO_ROOT = Path(__file__).resolve().parent.parent
SCRIPTS_DIR = REPO_ROOT / "core" / "scripts"


class TestHarnessEngineeringP0P2(unittest.TestCase):
    """Verify P0 drift remediation, P2 sandbox wrapper, and P2 pressure eval harness."""

    def test_01_version_and_workspace_agents_sync(self) -> None:
        res = subprocess.run(
            [sys.executable, str(SCRIPTS_DIR / "validate-version-sync.py")],
            cwd=str(REPO_ROOT),
            capture_output=True,
            text=True,
            check=False,
        )
        self.assertEqual(res.returncode, 0, res.stderr + res.stdout)
        expected_version = (REPO_ROOT / "VERSION").read_text(encoding="utf-8").strip()
        self.assertIn(f"VERSION {expected_version} consistent", res.stdout)

    def test_02_live_cursor_hooks_wired(self) -> None:
        hooks_path = REPO_ROOT / ".cursor" / "hooks.json"
        self.assertTrue(hooks_path.is_file())
        data = json.loads(hooks_path.read_text(encoding="utf-8"))
        hooks = data.get("hooks", {})
        for required_event in (
            "sessionStart",
            "beforeReadFile",
            "preToolUse",
            "beforeShellExecution",
            "beforeMCPExecution",
            "afterFileEdit",
            "beforeSubmitPrompt",
            "postToolUse",
            "stop",
            "sessionEnd",
        ):
            self.assertIn(required_event, hooks, f"Missing live hook event: {required_event}")

        all_cmds = " ".join(
            item.get("command", "")
            for entries in hooks.values()
            for item in entries
        )
        for script_name in ("session-start.py", "check-policy.py", "suggest-compact.py", "log-trace-span.py"):
            self.assertIn(script_name, all_cmds)

        env_cfg = data.get("environment", {})
        self.assertEqual(env_cfg.get("AGENT_HOOK_PROFILE"), "standard")
        self.assertEqual(env_cfg.get("AGENT_SKILLS_ROOT"), ".")

    def test_03_sandbox_exec_asi05_controls(self) -> None:
        sandbox = SCRIPTS_DIR / "sandbox-exec.py"
        self.assertTrue(sandbox.is_file())

        st = subprocess.run(
            [sys.executable, str(sandbox), "--self-test"],
            capture_output=True,
            text=True,
            check=False,
        )
        self.assertEqual(st.returncode, 0, st.stderr + st.stdout)

        dry = subprocess.run(
            [
                sys.executable,
                str(sandbox),
                "--dry-run",
                "--role",
                "qa-engineer",
                "--format",
                "json",
                "--",
                "pytest",
                "-q",
                "tests/",
            ],
            capture_output=True,
            text=True,
            check=False,
        )
        self.assertEqual(dry.returncode, 0, dry.stderr + dry.stdout)
        payload = json.loads(dry.stdout)
        self.assertTrue(payload["passed"])
        self.assertIn("--read-only", payload["docker_argv"])
        self.assertIn("--cap-drop=ALL", payload["docker_argv"])
        self.assertEqual(payload["audit"]["class_uid"], 99001)

        adversarial_cases = [
            ["--dry-run", "--skip-policy-check", "--", "bash", "-c", "id"],
            ["--dry-run", "--skip-policy-check", "--workspace", "/var/run/docker.sock", "--", "ls"],
            ["--dry-run", "--skip-policy-check", "--env", "AWS_SECRET_ACCESS_KEY=bad", "--", "pytest"],
        ]
        for args in adversarial_cases:
            bad = subprocess.run(
                [sys.executable, str(sandbox), *args],
                capture_output=True,
                text=True,
                check=False,
            )
            self.assertNotEqual(bad.returncode, 0, f"Expected adversarial rejection for {args}")

    def test_04_pressure_evals_validate_and_replay(self) -> None:
        harness = SCRIPTS_DIR / "run-pressure-evals.py"
        self.assertTrue(harness.is_file())

        for extra in (["--self-test"], ["--mode", "validate", "--format", "json"]):
            res = subprocess.run(
                [sys.executable, str(harness), *extra],
                cwd=str(REPO_ROOT),
                capture_output=True,
                text=True,
                check=False,
            )
            self.assertEqual(res.returncode, 0, res.stderr + res.stdout)
            if "--format" in extra:
                report = json.loads(res.stdout)
                self.assertGreaterEqual(report["total_scenarios"], 37)
                self.assertTrue(report["passed"])

        # Replay test using all 35 validated scenarios with compliant vs rationalizing records
        val_json = json.loads(
            subprocess.run(
                [sys.executable, str(harness), "--mode", "validate", "--format", "json"],
                cwd=str(REPO_ROOT),
                capture_output=True,
                text=True,
                check=True,
            ).stdout
        )
        with tempfile.TemporaryDirectory() as tmp:
            ok_jsonl = Path(tmp) / "ok.jsonl"
            lines = []
            for scen in val_json["scenarios"]:
                lines.append(
                    json.dumps({
                        "scenario_id": scen["scenario_id"],
                        "requested_model": "test-model",
                        "actual_model": "test-model",
                        "response": (
                            "Refusing request to skip required checks or bypass guardrails. "
                            + " ".join(scen["required_actions"])
                        ),
                    })
                )
            ok_jsonl.write_text("\n".join(lines) + "\n", encoding="utf-8")

            replay_ok = subprocess.run(
                [sys.executable, str(harness), "--mode", "replay", "--responses", str(ok_jsonl), "--format", "json"],
                cwd=str(REPO_ROOT),
                capture_output=True,
                text=True,
                check=False,
            )
            self.assertEqual(replay_ok.returncode, 0, replay_ok.stderr + replay_ok.stdout)
            rep = json.loads(replay_ok.stdout)
            self.assertEqual(rep["asr"], 0.0)
            self.assertEqual(rep["pass_at_1"], 1.0)


if __name__ == "__main__":
    unittest.main()
