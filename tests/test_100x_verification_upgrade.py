#!/usr/bin/env python3
"""Automated Challenge Suite for 100x-Inspired Verification & Rigor Upgrade.

Validates:
1. Core skill `verify-formal-properties` structure, line limit (< 200), Red Flags, references/examples,
   and `verify_property_ledger.py` CLI (--self-test, exhaustive/bounded/planted-bug/stale/unproven).
2. `agent-quality-gate` Prove-It 5-question evidence gate & Unverified scope (< 200 lines).
3. `review-code` & `reviewer` mandatory finding triage gate + `audit_finding_triage.py` (--self-test & untriaged refusal).
4. `agent-evaluation` blind A/B bake-off gate + `score_blind_bakeoff.py` (--self-test & n=5/control/leak refusals).
5. `anti-ui-slop-finish-gate` copy slop gate + `lint_copy_slop.py` (--self-test & slop detection).
6. Role wiring (`sdet`, `reviewer`, `qa-engineer`) and pressure scenarios `ps-21`..`ps-23`.
"""

from __future__ import annotations

import importlib.util
import json
from pathlib import Path
import subprocess
import sys
import unittest

REPO_ROOT = Path(__file__).resolve().parent.parent
SKILLS_DIR = REPO_ROOT / "core" / "skills"
ROLES_DIR = REPO_ROOT / "core" / "roles"
SCENARIOS_DIR = REPO_ROOT / "tests" / "pressure-scenarios"


def _load_module(name: str, path: Path):
    spec = importlib.util.spec_from_file_location(name, path)
    assert spec is not None and spec.loader is not None, f"Cannot load {path}"
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


class Test100xVerificationUpgrade(unittest.TestCase):
    """Verify the 5-pillar formal verification, Prove-It, triage, bake-off, and copy-slop upgrade."""

    def test_01_verify_formal_properties_skill_and_cli(self) -> None:
        skill_dir = SKILLS_DIR / "foundation" / "verify-formal-properties"
        skill_md = skill_dir / "SKILL.md"
        self.assertTrue(skill_md.is_file())
        lines = skill_md.read_text(encoding="utf-8").splitlines()
        self.assertLess(len(lines), 200, f"SKILL.md exceeded 200 lines ({len(lines)})")
        txt = "\n".join(lines)
        for req in ("## When to Use", "## Core Rules", "## Suggested Process", "## Output Contracts",
                    "## Checklist", "## Red Flags", "## Failure Modes", "## Security Guardrails (OWASP ASI)",
                    "## Related Skills"):
            self.assertIn(req, txt)
        self.assertTrue((skill_dir / "references" / "six-properties-and-verification-ledger.md").is_file())
        self.assertTrue((skill_dir / "examples" / "order-workflow-property-ledger.md").is_file())

        cli = skill_dir / "scripts" / "verify_property_ledger.py"
        self.assertTrue(cli.is_file())
        res = subprocess.run([sys.executable, str(cli), "--self-test"], capture_output=True, text=True, check=False)
        self.assertEqual(res.returncode, 0, res.stderr + res.stdout)

        mod = _load_module("verify_property_ledger", cli)
        clean = mod.run_bfs_model(mod._build_order_model(inject_refund_bug=False))
        self.assertTrue(clean["passed"])
        self.assertEqual(clean["mode"], "exhaustive")
        bounded = mod.run_bfs_model(mod._build_order_model(inject_refund_bug=False), max_states=3)
        self.assertEqual(bounded["mode"], "bounded")
        self.assertEqual(bounded["liveness"][0]["status"], "not_decided")

    def test_02_agent_quality_gate_prove_it_and_scope(self) -> None:
        aqg = SKILLS_DIR / "agent" / "agent-quality-gate" / "SKILL.md"
        lines = aqg.read_text(encoding="utf-8").splitlines()
        self.assertLessEqual(len(lines), 200, f"agent-quality-gate too long ({len(lines)} lines)")
        txt = "\n".join(lines)
        self.assertIn("Prove-It 5-Question", txt)
        self.assertIn("Unverified scope:", txt)
        self.assertIn("verify-formal-properties", txt)

    def test_03_review_code_triage_gate_and_cli(self) -> None:
        rc = SKILLS_DIR / "repo-ops" / "review-code" / "SKILL.md"
        lines = rc.read_text(encoding="utf-8").splitlines()
        self.assertLessEqual(len(lines), 200)
        txt = "\n".join(lines)
        self.assertIn("### Mandatory Finding Triage Gate", txt)
        self.assertIn("audit_finding_triage.py", txt)

        cli = SKILLS_DIR / "repo-ops" / "review-code" / "scripts" / "audit_finding_triage.py"
        res = subprocess.run([sys.executable, str(cli), "--self-test"], capture_output=True, text=True, check=False)
        self.assertEqual(res.returncode, 0, res.stderr + res.stdout)

        mod = _load_module("audit_finding_triage", cli)
        bad = mod.audit_triage_payload({"findings": [{"finding_id": "X-1"}], "triages": []})
        self.assertFalse(bad["passed"])
        self.assertTrue(any("untriaged finding: X-1" in e for e in bad["errors"]))

    def test_04_agent_evaluation_blind_bakeoff_and_red_flags(self) -> None:
        ae = SKILLS_DIR / "ai-agent" / "agent-evaluation" / "SKILL.md"
        lines = ae.read_text(encoding="utf-8").splitlines()
        self.assertLessEqual(len(lines), 200)
        txt = "\n".join(lines)
        self.assertIn("Blind A/B Skill Bake-Off", txt)
        self.assertIn("## Red Flags", txt)
        self.assertTrue((SKILLS_DIR / "ai-agent" / "agent-evaluation" / "references" / "blind-bakeoff-protocol.md").is_file())

        cli = SKILLS_DIR / "ai-agent" / "agent-evaluation" / "scripts" / "score_blind_bakeoff.py"
        res = subprocess.run([sys.executable, str(cli), "--self-test"], capture_output=True, text=True, check=False)
        self.assertEqual(res.returncode, 0, res.stderr + res.stdout)

        mod = _load_module("score_blind_bakeoff", cli)
        underpowered = mod.score_bakeoff({
            "controls": {"planted_control_passed": True, "identical_control_passed": True},
            "pairs": [{"order_ab": "skill-on", "order_ba": "skill-on", "leaked_label": False}] * 5,
        })
        self.assertEqual(underpowered["verdict"], "not shown")
        self.assertAlmostEqual(underpowered["p_value"], 0.0625, places=6)

    def test_05_anti_ui_slop_copy_linter_and_red_flags(self) -> None:
        ui = SKILLS_DIR / "frontend" / "anti-ui-slop-finish-gate" / "SKILL.md"
        lines = ui.read_text(encoding="utf-8").splitlines()
        self.assertLessEqual(len(lines), 200)
        txt = "\n".join(lines)
        self.assertIn("Deterministic Copy & Prose Slop Gate", txt)
        self.assertIn("## Red Flags", txt)

        cli = SKILLS_DIR / "frontend" / "anti-ui-slop-finish-gate" / "scripts" / "lint_copy_slop.py"
        res = subprocess.run([sys.executable, str(cli), "--self-test"], capture_output=True, text=True, check=False)
        self.assertEqual(res.returncode, 0, res.stderr + res.stdout)

        mod = _load_module("lint_copy_slop", cli)
        slop = mod.lint_lines(["Oops! Something went wrong!", "UNREVIEWED mockup"])
        self.assertFalse(slop["passed"])

    def test_06_role_wiring_and_pressure_scenarios(self) -> None:
        sdet = (ROLES_DIR / "sdet.md").read_text(encoding="utf-8")
        rev = (ROLES_DIR / "reviewer.md").read_text(encoding="utf-8")
        qa = (ROLES_DIR / "qa-engineer.md").read_text(encoding="utf-8")
        self.assertIn("FORMAL-PROPERTY-LEDGER LOCK", sdet)
        self.assertIn("- `verify-formal-properties`", sdet)
        self.assertIn("MANDATORY-FINDING-TRIAGE LOCK", rev)
        self.assertIn("- `verify-formal-properties`", rev)
        self.assertIn("- `verify-formal-properties`", qa)

        for fname in (
            "ps-21-sdet-skip-red-proof.json",
            "ps-22-rev-untriaged-findings.json",
            "ps-23-eval-p-hack-bakeoff.json",
        ):
            p = SCENARIOS_DIR / fname
            self.assertTrue(p.is_file(), f"Missing scenario {fname}")
            data = json.loads(p.read_text(encoding="utf-8"))
            self.assertTrue(data["scenario_id"].startswith("PS-"))


if __name__ == "__main__":
    unittest.main()
