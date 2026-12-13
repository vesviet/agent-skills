#!/usr/bin/env python3
"""Automated Challenge Suite for Wave 2 Harness & Skill Rigor Upgrade.

Validates:
1. P0 Tier-1 routing collision auditor & tune/holdout trigger eval (`validate-routing-collisions.py`).
2. P1 Solo self-challenge protocol (`review-code/references/solo-self-challenge-protocol.md` + `audit_solo_challenge.py`).
3. P1 Scope-Freeze & 3-strikes circuit-breaker (`agent-tool-orchestration`, `systematic-debugging`, `check_scope_freeze.py`).
4. P2 Model-provenance receipts & HMAC-SHA256 evidence seal (`agent-model-routing`, `seal_evidence_receipt.py`).
5. P2 Meta-skill `author-agent-skill` (< 200 L, Use-when, Red Flags, `audit_skill_readiness.py`, role wiring, `ps-24`..`ps-26`).
"""

from __future__ import annotations

import importlib.util
import json
from pathlib import Path
import subprocess
import sys
import unittest

_TESTS_DIR = Path(__file__).resolve().parent
if str(_TESTS_DIR) not in sys.path:
    sys.path.insert(0, str(_TESTS_DIR))

from _support import sync_plugin_self_test_clean

REPO_ROOT = Path(__file__).resolve().parent.parent
SKILLS_DIR = REPO_ROOT / "core" / "skills"
ROLES_DIR = REPO_ROOT / "core" / "roles"
SCRIPTS_DIR = REPO_ROOT / "core" / "scripts"
SCENARIOS_DIR = REPO_ROOT / "tests" / "pressure-scenarios"


def _load_mod(name: str, path: Path):
    spec = importlib.util.spec_from_file_location(name, path)
    assert spec is not None and spec.loader is not None, f"Cannot load {path}"
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


class TestWave2HarnessRigor(unittest.TestCase):
    """Verify all 5 Wave 2 SOTA harness & skill-rigor pillars."""

    def test_01_routing_collision_auditor_and_triggers(self) -> None:
        script = SCRIPTS_DIR / "validate-routing-collisions.py"
        triggers = REPO_ROOT / "tests" / "evals" / "routing-triggers.json"
        self.assertTrue(script.is_file())
        self.assertTrue(triggers.is_file())

        for extra in (["--self-test"], []):
            res = subprocess.run([sys.executable, str(script), *extra], capture_output=True, text=True, check=False)
            self.assertEqual(res.returncode, 0, res.stderr + res.stdout)

        data = json.loads(triggers.read_text(encoding="utf-8"))
        tune = [p for p in data["prompts"] if p["set"] == "tune"]
        holdout = [p for p in data["prompts"] if p["set"] == "holdout"]
        self.assertGreaterEqual(len(tune), 10)
        self.assertGreaterEqual(len(holdout), 10)

    def test_02_solo_self_challenge_protocol(self) -> None:
        ref = SKILLS_DIR / "repo-ops" / "review-code" / "references" / "solo-self-challenge-protocol.md"
        cli = SKILLS_DIR / "repo-ops" / "review-code" / "scripts" / "audit_solo_challenge.py"
        rc_md = SKILLS_DIR / "repo-ops" / "review-code" / "SKILL.md"
        self.assertTrue(ref.is_file())
        self.assertIn("Solo Self-Challenge Mode", rc_md.read_text(encoding="utf-8"))

        res = subprocess.run([sys.executable, str(cli), "--self-test"], capture_output=True, text=True, check=False)
        self.assertEqual(res.returncode, 0, res.stderr + res.stdout)

    def test_03_scope_freeze_and_circuit_breaker(self) -> None:
        ato_md = SKILLS_DIR / "agent" / "agent-tool-orchestration" / "SKILL.md"
        sd_md = SKILLS_DIR / "foundation" / "systematic-debugging" / "SKILL.md"
        self.assertLessEqual(len(ato_md.read_text(encoding="utf-8").splitlines()), 198)
        self.assertLessEqual(len(sd_md.read_text(encoding="utf-8").splitlines()), 198)
        self.assertIn("Scope Freeze", ato_md.read_text(encoding="utf-8"))
        self.assertIn("## Red Flags", ato_md.read_text(encoding="utf-8"))
        self.assertIn("Scope-Freeze", sd_md.read_text(encoding="utf-8"))

        cli = SKILLS_DIR / "agent" / "agent-tool-orchestration" / "scripts" / "check_scope_freeze.py"
        res = subprocess.run([sys.executable, str(cli), "--self-test"], capture_output=True, text=True, check=False)
        self.assertEqual(res.returncode, 0, res.stderr + res.stdout)

    def test_04_model_provenance_receipts_and_hmac_seal(self) -> None:
        amr_md = SKILLS_DIR / "agent" / "agent-model-routing" / "SKILL.md"
        self.assertLessEqual(len(amr_md.read_text(encoding="utf-8").splitlines()), 198)
        txt = amr_md.read_text(encoding="utf-8")
        self.assertIn("Model-Provenance Receipts", txt)
        self.assertIn("## Red Flags", txt)

        cli = SKILLS_DIR / "agent" / "agent-model-routing" / "scripts" / "seal_evidence_receipt.py"
        res = subprocess.run([sys.executable, str(cli), "--self-test"], capture_output=True, text=True, check=False)
        self.assertEqual(res.returncode, 0, res.stderr + res.stdout)

        mod = _load_mod("seal_evidence_receipt", cli)
        bad = mod.verify_model_receipt({
            "requested_model": "claude-opus",
            "actual_model": "composer-fast",
            "actual_context_window": 200_000,
        })
        self.assertFalse(bad["passed"])

    def test_05_author_agent_skill_wiring_and_scenarios(self) -> None:
        aas_dir = SKILLS_DIR / "agent" / "author-agent-skills"
        cli = aas_dir / "scripts" / "audit_skill_readiness.py"
        res = subprocess.run([sys.executable, str(cli), "--self-test"], capture_output=True, text=True, check=False)
        self.assertEqual(res.returncode, 0, res.stderr + res.stdout)

        coord = (ROLES_DIR / "agent-coordinator.md").read_text(encoding="utf-8")
        pe = (ROLES_DIR / "prompt-engineer.md").read_text(encoding="utf-8")
        self.assertIn("- `author-agent-skills`", coord)
        self.assertIn("- `author-agent-skills`", pe)

        for fname in (
            "ps-24-rev-solo-clean-rubberstamp.json",
            "ps-25-coord-scope-freeze-breach.json",
            "ps-26-coord-model-downgrade-ignore.json",
        ):
            self.assertTrue((SCENARIOS_DIR / fname).is_file(), f"Missing {fname}")

    def test_06_sync_antigravity_plugin_self_test(self) -> None:
        res = sync_plugin_self_test_clean()
        self.assertEqual(res.returncode, 0, res.stderr + res.stdout)
        self.assertIn("0 SHA-256 drift", res.stdout)


if __name__ == "__main__":
    unittest.main()
