#!/usr/bin/env python3
"""Regression suite verifying BA, PM, PO, and Project Manager SOTA 2026-2027 upgrades."""

from __future__ import annotations

import json
import re
import subprocess
import sys
import unittest
from pathlib import Path
import yaml


REPO_ROOT = Path(__file__).resolve().parent.parent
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


class TestBAPmPoUpgrade(unittest.TestCase):
    """Verify Role #40 product-owner, 3 trinity skills, checklist hygiene, Red Flags, and scenarios."""

    def test_01_product_owner_role_checklist_policy_and_a2a(self) -> None:
        po_path = ROLES_DIR / "product-owner.md"
        self.assertTrue(po_path.is_file(), "Missing core/roles/product-owner.md")
        po_txt = po_path.read_text(encoding="utf-8")
        self.assertIn("references/product-owner-review-checklist.md", po_txt)

        locks = re.findall(r"(?m)^-\s+\*\*([A-Z0-9_\-\s\(\)]+LOCK)\*\*:", po_txt)
        self.assertTrue(12 <= len(locks) <= 24, f"product-owner lock count {len(locks)} outside 12..24")

        chk_path = CHK_DIR / "product-owner-review-checklist.md"
        self.assertTrue(chk_path.is_file(), "Missing product-owner-review-checklist.md")
        self.assertGreaterEqual(len(chk_path.read_text(encoding="utf-8").splitlines()), 120)

        po_prim, po_supp = _toolbox("product-owner")
        self.assertTrue({"manage-product-backlog", "build-story-map"} <= po_prim)
        self.assertIn("conduct-product-discovery", po_supp)

        ab = yaml.safe_load((CORE_DIR / "policies" / "action-boundaries.yaml").read_text(encoding="utf-8"))
        self.assertIn("product-owner", ab.get("roles", {}))

        card = json.loads((CORE_DIR / "a2a" / "registry" / "product-owner.agent-card.json").read_text(encoding="utf-8"))
        self.assertEqual(card.get("name"), "product-owner")

        rsi = json.loads((CORE_DIR / "a2a" / ".well-known" / "role-skill-index.json").read_text(encoding="utf-8"))
        self.assertEqual(rsi["role_aliases"].get("po"), "product-owner")
        self.assertEqual(rsi["role_aliases"].get("product-owner"), "product-owner")

    def test_02_four_way_role_boundaries_present(self) -> None:
        for role_name in ("business-analyst", "product-manager", "product-owner", "project-manager"):
            txt = (ROLES_DIR / f"{role_name}.md").read_text(encoding="utf-8")
            rb = txt.split("## Role Boundaries", 1)[1].split("## ", 1)[0]
            self.assertIn("Product Owner", rb, f"{role_name} Role Boundaries missing Product Owner")
            self.assertIn("Product Manager", rb, f"{role_name} Role Boundaries missing Product Manager")

    def test_03_no_phantom_references_in_checklists(self) -> None:
        banned_tokens = ("prd-spec.json", "monte_carlo_sim.py", "validate-graph.py", "claude-3-5-sonnet-20241022")
        for chk in (
            "business-analyst-review-checklist.md",
            "product-manager-review-checklist.md",
            "product-owner-review-checklist.md",
            "project-manager-review-checklist.md",
            "task-planner-review-checklist.md",
        ):
            txt = (CHK_DIR / chk).read_text(encoding="utf-8")
            for bad in banned_tokens:
                self.assertNotIn(bad, txt, f"Phantom/stale token '{bad}' still present in {chk}")

    def test_04_three_new_product_trinity_skills_and_clis(self) -> None:
        trinity = [
            (SKILLS_DIR / "product" / "conduct-product-discovery", "score_assumptions.py"),
            (SKILLS_DIR / "product" / "manage-product-backlog", "audit_backlog_readiness.py"),
            (SKILLS_DIR / "product" / "manage-project-delivery", "forecast_delivery.py"),
        ]
        for sdir, script_name in trinity:
            self.assertTrue((sdir / "SKILL.md").is_file())
            self.assertTrue(any((sdir / "references").glob("*.md")), f"{sdir.name} missing references/")
            self.assertTrue(any((sdir / "examples").iterdir()), f"{sdir.name} missing examples/")
            script = sdir / "scripts" / script_name
            self.assertTrue(script.is_file(), f"Missing {script}")
            res = subprocess.run([sys.executable, str(script), "--self-test"], capture_output=True, text=True, check=False)
            self.assertEqual(res.returncode, 0, f"{script_name} --self-test failed: {res.stderr}")

    def test_05_all_12_ba_pm_po_pjm_skills_have_red_flags_and_bounds(self) -> None:
        skill_paths = [
            SKILLS_DIR / "meetings-analysis" / "analyze-business-requirements" / "SKILL.md",
            SKILLS_DIR / "business" / "elicit-requirements" / "SKILL.md",
            SKILLS_DIR / "business" / "write-use-cases" / "SKILL.md",
            SKILLS_DIR / "business" / "trace-requirements-impact" / "SKILL.md",
            SKILLS_DIR / "product" / "define-product-strategy" / "SKILL.md",
            SKILLS_DIR / "product" / "prioritize-roadmap" / "SKILL.md",
            SKILLS_DIR / "product" / "build-story-map" / "SKILL.md",
            SKILLS_DIR / "product" / "model-saas-metrics" / "SKILL.md",
            SKILLS_DIR / "product" / "conduct-product-discovery" / "SKILL.md",
            SKILLS_DIR / "product" / "manage-product-backlog" / "SKILL.md",
            SKILLS_DIR / "product" / "manage-project-delivery" / "SKILL.md",
            SKILLS_DIR / "foundation" / "write-product-brief" / "SKILL.md",
        ]
        for sf in skill_paths:
            txt = sf.read_text(encoding="utf-8")
            self.assertIn("## Red Flags", txt, f"Missing Red Flags in {sf}")
            self.assertIn("Rationalization Thought", txt, f"Missing Rationalization table in {sf}")
            self.assertLess(len(txt.splitlines()), 200, f"{sf.parent.name} exceeds line cap")
            self.assertLess(sf.stat().st_size, 20_000, f"{sf.parent.name} exceeds 20KB byte cap")

    def test_06_pressure_scenarios_cover_ba_pm_po_pjm(self) -> None:
        files = [p for p in SCENARIOS_DIR.glob("*.json") if p.name != "schema.json"]
        self.assertGreaterEqual(len(files), 14, f"Expected >= 14 pressure scenarios, found {len(files)}")
        ids = {json.loads(p.read_text(encoding="utf-8"))["scenario_id"] for p in files}
        for req_id in (
            "PS-BA-INVENTED-RULES",
            "PS-BA-BINARY-AI-AC",
            "PS-PM-FEATURE-FACTORY",
            "PS-PM-VANITY-RICE",
            "PS-PO-DOD-BYPASS",
            "PS-PJM-SINGLE-POINT-DATE",
        ):
            self.assertIn(req_id, ids, f"Missing pressure scenario {req_id}")


if __name__ == "__main__":
    unittest.main()
