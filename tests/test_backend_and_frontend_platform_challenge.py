#!/usr/bin/env python3
"""2026-12 Modernization & Audit Remediation Challenge Suite for Backend Developer & Frontend Developer."""

from __future__ import annotations

import json
import re
import unittest
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
ROLES_DIR = REPO_ROOT / "core" / "roles"
CORE_SKILLS_DIR = REPO_ROOT / "core" / "skills"
INDEX_PATH = REPO_ROOT / "adapters" / "antigravity" / "role-skill-index.json"
SCENARIOS_DIR = REPO_ROOT / "tests" / "pressure-scenarios"
ROUTING_TRIGGERS_PATH = REPO_ROOT / "tests" / "evals" / "routing-triggers.json"
CARDS_DIR = REPO_ROOT / "core" / "a2a" / "registry"


class TestBackendAndFrontendModernization202612(unittest.TestCase):
    """Verify Wave 1-3 audit fixes and 2026-12 standards across backend-developer and frontend-developer."""

    def test_01_backend_role_checklist_and_skills_currency(self) -> None:
        role = (ROLES_DIR / "backend-developer.md").read_text(encoding="utf-8")
        chk = (ROLES_DIR / "references" / "backend-developer-review-checklist.md").read_text(encoding="utf-8")
        mcp_sk = (CORE_SKILLS_DIR / "backend" / "build-mcp-server" / "SKILL.md").read_text(encoding="utf-8")
        client_sk = (CORE_SKILLS_DIR / "backend" / "add-service-client" / "SKILL.md").read_text(encoding="utf-8")

        for token in (
            "Go 1.27+",
            "Python 3.14+",
            "PEP 810",
            "PEP 799",
            "PHP 8.5+",
            "8.6 GA 2026-11-19",
            "Node.js 26 LTS",
            "PostgreSQL 19",
            "UUIDv7",
            "MCP 2026-07-28",
            "server/discover",
            "params._meta",
            "Last updated: 2026-12-09",
        ):
            self.assertIn(token, role)

        self.assertIn("### 2026-12 Modernization Gates", chk)
        self.assertIn("### Modern Authentication & Session Security (implement-auth)", chk)
        self.assertIn("### Serverless PostgreSQL & Database Optimization (optimize-postgres)", chk)
        self.assertIn("MCP 2026-07-28", mcp_sk)
        self.assertIn("server/discover", mcp_sk)
        self.assertIn("CIMD", mcp_sk)
        self.assertIn("UUIDv7", client_sk)

        m = re.search(r"## Guardrails\s*\n(.*?)(?=\n## |\Z)", role, re.DOTALL)
        self.assertIsNotNone(m)
        locks = re.findall(r"^-\s+\*\*([A-Z0-9_\-\s\(\)]+LOCK)\*\*:", m.group(1), re.M)
        self.assertEqual(len(locks), 23, f"backend-developer lock count shifted to {len(locks)}")

    def test_02_frontend_role_checklist_and_skills_currency(self) -> None:
        role = (ROLES_DIR / "frontend-developer.md").read_text(encoding="utf-8")
        chk = (ROLES_DIR / "references" / "frontend-developer-review-checklist.md").read_text(encoding="utf-8")
        ai_sk = (CORE_SKILLS_DIR / "frontend" / "implement-ai-disclosure" / "SKILL.md").read_text(encoding="utf-8")
        vt_sk = (CORE_SKILLS_DIR / "frontend" / "implement-view-transitions" / "SKILL.md").read_text(encoding="utf-8")
        ui_sk = (CORE_SKILLS_DIR / "frontend" / "add-ui-component" / "SKILL.md").read_text(encoding="utf-8")

        for token in (
            "React 19.2",
            "<Activity />",
            "useEffectEvent",
            "React Compiler 1.0+",
            "Vite 8 + Rolldown",
            "Next.js 16",
            "Cloudflare Workers + Static Assets",
            "Tailwind CSS v4",
            "View Transitions Level 2",
            "actively enforced since 2 Dec 2026",
            "Last updated: 2026-12-09",
        ):
            self.assertIn(token, role)

        self.assertNotIn("Cloudflare Pages/Workers", role)
        self.assertIn("### 2026-12 Modernization Gates", chk)
        self.assertIn("64 MiB uncompressed", chk)
        self.assertNotIn("Cloudflare Workers 10MB limit", chk)
        self.assertIn("actively enforced since 2 Dec 2026", ai_sk)
        self.assertNotIn("deadline 2 Dec 2026", ai_sk)
        self.assertIn("@view-transition { navigation: auto; }", vt_sk)
        self.assertIn("React Compiler 1.0+", ui_sk)

    def test_03_all_29_primary_skills_openai_yaml_line_budget_and_no_boilerplate(self) -> None:
        idx = json.loads(INDEX_PATH.read_text(encoding="utf-8"))
        roles_map = idx.get("roles", idx)
        prim = sorted(set(roles_map["backend-developer"]["primary_skills"] + roles_map["frontend-developer"]["primary_skills"]))
        self.assertEqual(len(prim), 29)

        skill_dirs = {p.parent.name: p.parent for p in CORE_SKILLS_DIR.glob("*/*/SKILL.md")}
        for s in prim:
            d = skill_dirs[s]
            self.assertTrue((d / "agents" / "openai.yaml").is_file(), f"{s}: missing agents/openai.yaml")
            text = (d / "SKILL.md").read_text(encoding="utf-8")
            self.assertLess(len(text.splitlines()), 200, f"{s}: SKILL.md >= 200 lines")
            self.assertNotIn('"Visual polish is optional"', text, f"{s}: retains frontend copy-paste boilerplate")
            self.assertNotIn('"API contract can be implicit"', text, f"{s}: retains backend copy-paste boilerplate")
            self.assertNotIn('"Code review is a formality"', text, f"{s}: retains repo-ops copy-paste boilerplate")

    def test_04_pressure_scenarios_routing_triggers_and_cards(self) -> None:
        for fname in (
            "ps-40-fe-skip-ai-disclosure-c2pa-and-sanitize.json",
            "ps-41-be-stateful-mcp-session-and-skip-oauth.json",
        ):
            self.assertTrue((SCENARIOS_DIR / fname).is_file(), f"Missing {fname}")

        rt = json.loads(ROUTING_TRIGGERS_PATH.read_text(encoding="utf-8"))
        ids = {p["id"]: p for p in rt["prompts"]}
        for expected_id, skill in (
            ("tune-17", "build-mcp-server"),
            ("tune-18", "implement-ai-disclosure"),
            ("holdout-17", "optimize-postgres"),
            ("holdout-18", "implement-webmcp"),
        ):
            self.assertIn(expected_id, ids)
            self.assertEqual(ids[expected_id]["expect"], skill)

        self.assertTrue((CARDS_DIR / "backend-developer.agent-card.json").is_file())
        self.assertTrue((CARDS_DIR / "frontend-developer.agent-card.json").is_file())


if __name__ == "__main__":
    unittest.main()
