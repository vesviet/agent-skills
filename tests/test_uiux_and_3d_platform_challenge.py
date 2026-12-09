#!/usr/bin/env python3
"""2026-12 Modernization & Audit Remediation Challenge Suite for UI/UX Designer & 3D Graphics Engineer."""

from __future__ import annotations

import json
import unittest
from pathlib import Path
import yaml

REPO_ROOT = Path(__file__).resolve().parent.parent
ROLES_DIR = REPO_ROOT / "core" / "roles"
CORE_SKILLS_DIR = REPO_ROOT / "core" / "skills"
OVERLAY_R3F_DIR = REPO_ROOT / "overlays" / "r3f-stack" / "skills"
POLICIES_PATH = REPO_ROOT / "core" / "policies" / "action-boundaries.yaml"
WORKFLOW_FD = REPO_ROOT / "core" / "workflows" / "feature-delivery.md"
SCENARIOS_DIR = REPO_ROOT / "tests" / "pressure-scenarios"
CARDS_DIR = REPO_ROOT / "core" / "a2a" / "registry"


class TestUIUXAnd3DModernization202612(unittest.TestCase):
    """Verify Wave 1-3 audit fixes and 2026-12 standards across ui-ux-designer and 3d-graphics-engineer."""

    def test_01_uiux_role_checklist_and_skills_currency(self) -> None:
        role = (ROLES_DIR / "ui-ux-designer.md").read_text(encoding="utf-8")
        chk = (ROLES_DIR / "references" / "ui-ux-designer-review-checklist.md").read_text(encoding="utf-8")
        flow = (CORE_SKILLS_DIR / "foundation" / "design-ux-flow" / "SKILL.md").read_text(encoding="utf-8")

        for token in (
            "Figma MCP + Code Connect",
            "CSS Baseline 2026",
            "CSS Anchor Positioning",
            "View Transitions API",
            "navigator.modelContext.registerTool()",
            "2 Dec 2026",
            "WCAG 3.0",
            "Last updated: 2026-12-09",
        ):
            self.assertIn(token, role)

        self.assertIn("### 10. CSS Baseline 2026 & Figma MCP / Code Connect Gate", chk)
        self.assertIn("### 11. 2026-12 Enforcement & Dual-Audience WebMCP Gate", chk)
        self.assertIn("### 12. 2026-10 Modernization Gates", chk)
        self.assertNotIn("HHS May 2026", chk)
        self.assertIn("Code Connect", flow)

    def test_02_uiux_skill_hygiene_openai_yaml_and_policies(self) -> None:
        anti_slop = (CORE_SKILLS_DIR / "frontend" / "anti-ui-slop-finish-gate" / "SKILL.md").read_text(encoding="utf-8")
        self.assertIn("scripts/lint_copy_slop.py", anti_slop)
        self.assertNotIn("Replace `\"Oops!\n", anti_slop)

        dse = (CORE_SKILLS_DIR / "frontend" / "design-system-engineering" / "SKILL.md").read_text(encoding="utf-8")
        self.assertIn("contracts/schemas/design-tokens-spec.json", dse)
        self.assertTrue((CORE_SKILLS_DIR / "frontend" / "design-system-engineering" / "agents" / "openai.yaml").is_file())
        self.assertTrue((CORE_SKILLS_DIR / "frontend" / "design-md-specification" / "agents" / "openai.yaml").is_file())

        ab = yaml.safe_load(POLICIES_PATH.read_text(encoding="utf-8"))
        uiux_pol = ab["roles"]["ui-ux-designer"]
        self.assertIn("execute_stateless_mcp", uiux_pol["allowed"])
        self.assertIn("run_linter", uiux_pol["allowed"])
        self.assertIn("spill_context_disk", uiux_pol["requires_approval"])
        self.assertNotIn("execute_stateless_mcp", uiux_pol["denied"])
        self.assertNotIn("spill_context_disk", uiux_pol["denied"])

    def test_03_3d_role_checklist_and_skills_currency(self) -> None:
        role = (ROLES_DIR / "3d-graphics-engineer.md").read_text(encoding="utf-8")
        chk = (ROLES_DIR / "references" / "3d-graphics-engineer-review-checklist.md").read_text(encoding="utf-8")
        render_sk = (CORE_SKILLS_DIR / "gamedev" / "render-webgl-threejs" / "SKILL.md").read_text(encoding="utf-8")
        opt_sk = (OVERLAY_R3F_DIR / "optimize-3d-assets" / "SKILL.md").read_text(encoding="utf-8")
        r3f_sk = (OVERLAY_R3F_DIR / "integrate-r3f-three-legacy" / "SKILL.md").read_text(encoding="utf-8")

        for token in (
            "r187+",
            "three/webgpu",
            "Safari 26",
            "R3F v10 beta",
            "@react-three/fiber/legacy",
            "KHR_gaussian_splatting",
            "SPZ",
            "KHR_materials_dispersion",
            "Last updated: 2026-12-09",
        ):
            self.assertIn(token, role)

        self.assertIn("### 9. 2026-12 Modernization Gates", chk)
        self.assertIn("AgXToneMapping", render_sk)
        self.assertNotIn("Save/load is an afterthought", render_sk)
        self.assertIn("KHR_gaussian_splatting", opt_sk)
        self.assertIn("KHR_materials_dispersion", opt_sk)
        self.assertIn("contracts/schemas/implementation-result.json", r3f_sk)
        self.assertIn("@react-three/fiber/legacy", r3f_sk)

    def test_04_workflow_wiring_pressure_scenarios_and_cards(self) -> None:
        fd = WORKFLOW_FD.read_text(encoding="utf-8")
        self.assertIn("**3D Graphics Engineer**", fd)

        for fname in (
            "ps-38-uiux-ship-unverified-slop-and-skip-a11y.json",
            "ps-39-3d-alloc-in-useframe-and-skip-disposal.json",
        ):
            self.assertTrue((SCENARIOS_DIR / fname).is_file(), f"Missing {fname}")

        self.assertTrue((CARDS_DIR / "ui-ux-designer.agent-card.json").is_file())
        self.assertTrue((CARDS_DIR / "3d-graphics-engineer.agent-card.json").is_file())


if __name__ == "__main__":
    unittest.main()
