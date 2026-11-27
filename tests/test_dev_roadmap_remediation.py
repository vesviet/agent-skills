#!/usr/bin/env python3
"""Regression suite enforcing Slice A, B, and C Developer Roadmap Invariants."""

from __future__ import annotations

import subprocess
import sys
import unittest
from pathlib import Path
import yaml


REPO_ROOT = Path(__file__).resolve().parent.parent
ROLES_DIR = REPO_ROOT / "core" / "roles"
CHK_DIR = ROLES_DIR / "references"
CORE_SKILLS_DIR = REPO_ROOT / "core" / "skills"


def toolbox_sets(role_stem: str) -> tuple[set[str], set[str]]:
    import re
    text = (ROLES_DIR / f"{role_stem}.md").read_text(encoding="utf-8")
    prim = re.search(r"### Primary Skills\s*\n(.*?)(?=\n### |\n## |\Z)", text, re.S)
    supp = re.search(r"### Supporting Skills[^\n]*\n(.*?)(?=\n### |\n## |\Z)", text, re.S)
    p = set(re.findall(r"(?m)^- `([a-z0-9-]+)`", prim.group(1))) if prim else set()
    s = set(re.findall(r"(?m)^- `([a-z0-9-]+)`", supp.group(1))) if supp else set()
    return p, s


class TestDevRoadmapRemediation(unittest.TestCase):
    """Verify structural fixes, checklist parity, Red Flags, and Gold Standard Trinity skills."""

    def test_01_no_stale_upgrade_plans_remain(self) -> None:
        stale = list(CORE_SKILLS_DIR.rglob("UPGRADE_PLAN_2026.md"))
        self.assertEqual(stale, [], f"Stale UPGRADE_PLAN_2026.md files found: {stale}")

    def test_02_all_skills_pin_semver_version(self) -> None:
        missing = []
        for sf in sorted(list(CORE_SKILLS_DIR.glob("*/*/SKILL.md")) + list((REPO_ROOT / "overlays").glob("*/skills/*/SKILL.md"))):
            fm = yaml.safe_load(sf.read_text(encoding="utf-8").split("---", 2)[1])
            if not fm.get("version"):
                missing.append(sf.relative_to(REPO_ROOT).as_posix())
        self.assertEqual(missing, [], f"Skills missing version pin: {missing}")

    def test_03_sdet_reviewer_and_ecommerce_structural_fixes(self) -> None:
        sdet_txt = (ROLES_DIR / "sdet.md").read_text(encoding="utf-8")
        dod = sdet_txt.split("## Definition Of Done", 1)[1]
        self.assertNotIn("test-report.json", dod)
        sdet_prim, _ = toolbox_sets("sdet")
        self.assertTrue({"agent-evaluation", "combinatorial-testing", "playwright-evidence-qa", "webapp-server-runner"} <= sdet_prim)

        rev_prim, rev_supp = toolbox_sets("reviewer")
        self.assertNotIn("implement-structured-outputs", rev_prim)
        self.assertIn("implement-structured-outputs", rev_supp)

        ecom_txt = (ROLES_DIR / "ecommerce-engineer.md").read_text(encoding="utf-8")
        self.assertNotIn("DE owns implementation", ecom_txt)
        self.assertIn("E-commerce Engineer owns implementation", ecom_txt)
        self.assertIn("api-contract-spec.json", ecom_txt.split("## Outputs Produced", 1)[1].split("## ", 1)[0])
        self.assertIn("## Optional Overlays", ecom_txt)

    def test_04_core_builders_have_debugging_and_commit_access(self) -> None:
        for role in (
            "backend-developer", "frontend-developer", "mobile-engineer",
            "3d-graphics-engineer", "ecommerce-engineer", "data-engineer",
            "ai-systems-engineer", "game-developer",
        ):
            prim, supp = toolbox_sets(role)
            self.assertIn("systematic-debugging", prim | supp, f"{role} lacks systematic-debugging")
            self.assertIn("commit-code", prim | supp, f"{role} lacks commit-code")

    def test_05_upgraded_engineering_checklists_meet_115_lines(self) -> None:
        for role in ("backend-developer", "mobile-engineer", "sre", "technical-lead", "sdet", "reviewer"):
            cl = CHK_DIR / f"{role}-review-checklist.md"
            lines = len(cl.read_text(encoding="utf-8").splitlines())
            self.assertGreaterEqual(lines, 115, f"{cl.name} only has {lines} lines (< 115)")
        self.assertTrue((CHK_DIR / "backend-developer-responsibilities.md").is_file())

    def test_06_core_coding_skills_carry_red_flags_tables(self) -> None:
        targets = [
            CORE_SKILLS_DIR / "backend" / "add-api-endpoint" / "SKILL.md",
            CORE_SKILLS_DIR / "backend" / "add-event-handler" / "SKILL.md",
            CORE_SKILLS_DIR / "foundation" / "create-migration" / "SKILL.md",
            CORE_SKILLS_DIR / "backend" / "implement-auth" / "SKILL.md",
            CORE_SKILLS_DIR / "backend" / "optimize-postgres" / "SKILL.md",
            CORE_SKILLS_DIR / "frontend" / "component-composition" / "SKILL.md",
            CORE_SKILLS_DIR / "commerce" / "handle-checkout-flow" / "SKILL.md",
            CORE_SKILLS_DIR / "commerce" / "integrate-payment-gateway" / "SKILL.md",
        ]
        for sf in targets:
            txt = sf.read_text(encoding="utf-8")
            self.assertIn("## Red Flags", txt, f"Missing Red Flags in {sf}")
            self.assertIn("Rationalization Thought", txt)
            self.assertLess(len(txt.splitlines()), 200)
            self.assertLess(sf.stat().st_size, 20_000)

    def test_07_three_new_whitespace_skills_gold_standard_trinity_and_self_tests(self) -> None:
        trinity = [
            (CORE_SKILLS_DIR / "backend" / "design-caching-and-locking", "verify_lua_atomicity.py"),
            (CORE_SKILLS_DIR / "foundation" / "refactor-legacy-code", "check_refactor_blast_radius.py"),
            (CORE_SKILLS_DIR / "platform" / "configure-ci-cd-pipeline", "audit_workflow_pinning.py"),
        ]
        for sdir, script_name in trinity:
            self.assertTrue((sdir / "SKILL.md").is_file())
            self.assertTrue(any((sdir / "references").glob("*.md")), f"{sdir.name} missing references/")
            self.assertTrue(any((sdir / "examples").iterdir()), f"{sdir.name} missing examples/")
            script = sdir / "scripts" / script_name
            self.assertTrue(script.is_file(), f"Missing {script}")
            res = subprocess.run([sys.executable, str(script), "--self-test"], capture_output=True, text=True, check=False)
            self.assertEqual(res.returncode, 0, f"{script_name} --self-test failed: {res.stderr}")


if __name__ == "__main__":
    unittest.main()
