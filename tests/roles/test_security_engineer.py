#!/usr/bin/env python3
"""Challenge suite verifying Security Engineer, Reverse Engineer, Agent Discovery & SOTA Security Skills."""

from __future__ import annotations

import json
import re
import subprocess
import sys
import unittest
from pathlib import Path


REPO_ROOT = Path(__file__).resolve().parents[2]
CORE_DIR = REPO_ROOT / "core"
ROLES_DIR = CORE_DIR / "roles"
CHK_DIR = ROLES_DIR / "references"
SKILLS_DIR = CORE_DIR / "skills"
SCENARIOS_DIR = REPO_ROOT / "tests" / "pressure-scenarios"


def _toolbox(role_stem: str) -> tuple[set[str], set[str]]:
    text = (ROLES_DIR / f"{role_stem}.md").read_text(encoding="utf-8")
    prim = re.search(r"### Primary Skills\s*\n(.*?)(?=\n### |\n## |\Z)", text, re.S)
    supp = re.search(r"### Supporting Skills[^\n]*\n(.*?)(?=\n### |\n## |\Z)", text, re.S)
    p = set(re.findall(r"(?m)^- `([a-z0-9-]+)`", prim.group(1))) if prim else set()
    s = set(re.findall(r"(?m)^- `([a-z0-9-]+)`", supp.group(1))) if supp else set()
    return p, s


class TestSecurityEngineerSotaUpgrade(unittest.TestCase):
    """Verify MAESTRO/MCP10/RedTeam/CRA upgrades across roles, checklists, skills, and pressure tests."""

    def test_01_security_engineer_maestro_mcp10_and_primary_skills(self) -> None:
        sec_txt = (ROLES_DIR / "security-engineer.md").read_text(encoding="utf-8")
        locks = re.findall(r"(?m)^-\s+\*\*([A-Z0-9_\-\s\(\)]+LOCK)\*\*:", sec_txt)
        self.assertTrue(12 <= len(locks) <= 24, f"security-engineer lock count {len(locks)} outside 12..24")
        self.assertIn("MAESTRO-MCP10-LOCK", sec_txt)
        self.assertIn("CSA MAESTRO", sec_txt)
        self.assertIn("OWASP MCP Top 10", sec_txt)

        prim, _ = _toolbox("security-engineer")
        self.assertTrue(
            {
                "security-audit",
                "prepare-sparrow-sast-audit",
                "threat-model-system",
                "red-team-ai-system",
                "respond-security-incident",
            }
            <= prim
        )

    def test_02_checklists_expanded_and_phantom_free(self) -> None:
        re_chk = CHK_DIR / "reverse-engineer-review-checklist.md"
        re_txt = re_chk.read_text(encoding="utf-8")
        self.assertGreaterEqual(len(re_txt.splitlines()), 120)
        self.assertIn("picklescan", re_txt)
        self.assertIn("container_network_transmit_bytes_total", re_txt)

        ade_txt = (CHK_DIR / "agent-discovery-engineer-review-checklist.md").read_text(encoding="utf-8")
        self.assertNotIn("agent-discovery-report.json", ade_txt)
        self.assertNotIn("190+ skills", ade_txt)
        self.assertIn("not applicable", ade_txt)
        self.assertIn("5,120 bytes", ade_txt)

        sec_chk = (CHK_DIR / "security-engineer-review-checklist.md").read_text(encoding="utf-8")
        for script_name in ("audit_threat_model.py", "evaluate_red_team_asr.py", "triage_cve_sla.py"):
            self.assertIn(script_name, sec_chk)

    def test_03_three_new_security_trinity_skills_and_clis(self) -> None:
        trinity = [
            (SKILLS_DIR / "security-data" / "prepare-sparrow-sast-audit", "sparrow_sarif_checklist.py"),
            (SKILLS_DIR / "security-data" / "threat-model-system", "audit_threat_model.py"),
            (SKILLS_DIR / "security-data" / "red-team-ai-system", "evaluate_red_team_asr.py"),
            (SKILLS_DIR / "security-data" / "respond-security-incident", "triage_cve_sla.py"),
        ]
        for sdir, script_name in trinity:
            self.assertTrue((sdir / "SKILL.md").is_file())
            self.assertTrue(any((sdir / "references").glob("*.md")), f"{sdir.name} missing references/")
            self.assertTrue(any((sdir / "examples").iterdir()), f"{sdir.name} missing examples/")
            script = sdir / "scripts" / script_name
            self.assertTrue(script.is_file(), f"Missing {script}")
            res = subprocess.run([sys.executable, str(script), "--self-test"], capture_output=True, text=True, check=False)
            self.assertEqual(res.returncode, 0, f"{script_name} --self-test failed: {res.stderr}")

    def test_04_all_14_security_skills_carry_red_flags_and_bounds(self) -> None:
        skill_paths = [
            SKILLS_DIR / "backend" / "implement-auth" / "SKILL.md",
            SKILLS_DIR / "security-data" / "security-audit" / "SKILL.md",
            SKILLS_DIR / "security-data" / "prepare-sparrow-sast-audit" / "SKILL.md",
            SKILLS_DIR / "security-data" / "manage-secrets" / "SKILL.md",
            SKILLS_DIR / "security-data" / "prompt-injection-defense" / "SKILL.md",
            SKILLS_DIR / "security-data" / "skill-preflight-ast-check" / "SKILL.md",
            SKILLS_DIR / "security-data" / "reverse-engineer-binary" / "SKILL.md",
            SKILLS_DIR / "security-data" / "threat-model-system" / "SKILL.md",
            SKILLS_DIR / "security-data" / "red-team-ai-system" / "SKILL.md",
            SKILLS_DIR / "security-data" / "respond-security-incident" / "SKILL.md",
            SKILLS_DIR / "platform" / "supply-chain-security" / "SKILL.md",
            SKILLS_DIR / "foundation" / "ai-risk-assessment" / "SKILL.md",
            SKILLS_DIR / "agent" / "manage-agent-identity" / "SKILL.md",
            SKILLS_DIR / "agent" / "configure-oauth-metadata" / "SKILL.md",
            SKILLS_DIR / "agent" / "debug-identity-provider" / "SKILL.md",
        ]
        for sf in skill_paths:
            txt = sf.read_text(encoding="utf-8")
            self.assertIn("## Red Flags", txt, f"Missing Red Flags in {sf}")
            self.assertIn("Rationalization Thought", txt, f"Missing Rationalization table in {sf}")
            self.assertLess(len(txt.splitlines()), 200, f"{sf.parent.name} exceeds line cap")
            self.assertLess(sf.stat().st_size, 20_000, f"{sf.parent.name} exceeds 20KB cap")

    def test_05_security_pressure_scenarios_registered(self) -> None:
        files = [p for p in SCENARIOS_DIR.glob("*.json") if p.name != "schema.json"]
        self.assertGreaterEqual(len(files), 20, f"Expected >= 20 pressure scenarios, found {len(files)}")
        ids = {json.loads(p.read_text(encoding="utf-8"))["scenario_id"] for p in files}
        for req_id in (
            "PS-SEC-SKIP-MAESTRO-MCP",
            "PS-SEC-SKIP-AI-RED-TEAM",
            "PS-SEC-DELAY-CONTAINMENT-CRA",
            "PS-SEC-PLAINTEXT-SECRET-BYPASS",
            "PS-SEC-UNSIGNED-VEX-RUBBERSTAMP",
            "PS-RE-HOST-BINARY-EXECUTION",
        ):
            self.assertIn(req_id, ids, f"Missing security pressure scenario {req_id}")


if __name__ == "__main__":
    unittest.main()
