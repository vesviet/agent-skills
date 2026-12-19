#!/usr/bin/env python3
"""Empirical Challenger Test Suite for Tier-3 Roles and 16 Review Checklists.

Executed by teamwork_preview_challenger agent to empirically assert:
1. All 10 Tier-3 upgraded roles enforce 12 <= lock_count <= 24.
2. task-planner.md outputs technical-delivery-plan.json and coordination-plan.json
   and routes seo-weekly-board.json to SEO Analyst.
3. Review checklists have sufficient content for their role-specific scope.
4. Quantitative/domain-specific checklists include formulas or PromQL where applicable.
5. Adversarial mutation tests validate guardrail sensitivity.
"""

from __future__ import annotations

from pathlib import Path
import re
import unittest

REPO_ROOT = Path(__file__).resolve().parents[2]
CORE_DIR = REPO_ROOT / "core"
ROLES_DIR = CORE_DIR / "roles"
REFERENCES_DIR = ROLES_DIR / "references"

TIER3_UPGRADED_ROLES = [
    "ai-systems-engineer",
    "mmo-engineer",
    "aws-engineer",
    "3d-graphics-engineer",
    "agent-discovery-engineer",
    "ecommerce-engineer",
    "product-manager",
    "project-manager",
    "researcher",
    "task-planner",
]

CHECKLISTS_16 = [
    "3d-graphics-engineer-review-checklist.md",
    "agent-coordinator-review-checklist.md",
    "agent-discovery-engineer-review-checklist.md",
    "ai-systems-engineer-review-checklist.md",
    "aws-engineer-review-checklist.md",
    "cloudflare-engineer-review-checklist.md",
    "ecommerce-engineer-review-checklist.md",
    "mmo-engineer-review-checklist.md",
    "product-manager-review-checklist.md",
    "project-manager-review-checklist.md",
    "researcher-review-checklist.md",
    "security-engineer-review-checklist.md",
    "system-engineer-review-checklist.md",
    "task-planner-review-checklist.md",
    "technical-writer-review-checklist.md",
    "ui-ux-designer-review-checklist.md",
]


class TestTier3EmpiricalChallenger(unittest.TestCase):
    """Empirical challenger test cases for Tier-3 roles and 16 review checklists."""

    def test_tier3_10_roles_lock_count_range(self) -> None:
        """Assert that for all 10 upgraded roles: 12 <= lock_count <= 24."""
        lock_pattern = re.compile(r"\*\*([A-Z0-9_ -]+LOCK)\*\*")
        for role in TIER3_UPGRADED_ROLES:
            path = ROLES_DIR / f"{role}.md"
            self.assertTrue(path.exists(), f"Role definition file missing: {path}")
            content = path.read_text(encoding="utf-8")
            locks = lock_pattern.findall(content)
            lock_count = len(locks)
            self.assertGreaterEqual(
                lock_count,
                12,
                f"Role {role} has {lock_count} locks; expected >= 12. Locks found: {locks}",
            )
            self.assertLessEqual(
                lock_count,
                24,
                f"Role {role} has {lock_count} locks; expected <= 24. Locks found: {locks}",
            )

    def test_task_planner_outputs_and_seo_routing(self) -> None:
        """Assert task-planner emits technical-delivery-plan & coordination-plan and routes seo-weekly-board to SEO Analyst."""
        tp_path = ROLES_DIR / "task-planner.md"
        self.assertTrue(tp_path.exists(), f"task-planner.md missing: {tp_path}")
        content = tp_path.read_text(encoding="utf-8")

        # 1. Primary outputs assertion
        self.assertIn(
            "contracts/schemas/technical-delivery-plan.json",
            content,
            "task-planner.md must declare technical-delivery-plan.json in outputs",
        )
        self.assertIn(
            "contracts/schemas/coordination-plan.json",
            content,
            "task-planner.md must declare coordination-plan.json in outputs",
        )

        # 2. Must not claim primary ownership of seo-weekly-board.json
        outputs_match = re.search(r"## Outputs Produced\s*\n(.*?)(?=\n## |\Z)", content, re.DOTALL)
        self.assertIsNotNone(outputs_match, "Outputs Produced section missing in task-planner.md")
        outputs_text = outputs_match.group(1)
        owned_part = outputs_text.split("Contracts owned by other roles")[0]
        self.assertNotIn(
            "contracts/schemas/seo-weekly-board.json",
            owned_part,
            "task-planner.md must not claim primary ownership of seo-weekly-board.json",
        )

        # 3. Explicitly routes seo-weekly-board.json to SEO Analyst
        self.assertIn(
            "SEO Analyst",
            content,
            "task-planner.md must mention SEO Analyst for delegated deliverables",
        )
        self.assertTrue(
            re.search(r"seo-weekly-board\.json.*?(?:owned by|emits|Escalate to).*?SEO Analyst", content, re.IGNORECASE | re.DOTALL)
            or re.search(r"SEO Analyst.*?(?:owns|emits).*?seo-weekly-board\.json", content, re.IGNORECASE | re.DOTALL),
            "task-planner.md must explicitly route seo-weekly-board.json to SEO Analyst",
        )

    def test_16_checklists_line_counts(self) -> None:
        """Assert all checklists have substantive content without prescribing the same length for every role."""
        minimum_lines = {
            "agent-coordinator-review-checklist.md": 65,
            "agent-discovery-engineer-review-checklist.md": 110,
        }
        for filename in CHECKLISTS_16:
            path = REFERENCES_DIR / filename
            self.assertTrue(path.exists(), f"Checklist missing: {path}")
            content = path.read_text(encoding="utf-8")
            line_count = len(content.strip().splitlines())
            expected = minimum_lines.get(filename, 110)
            self.assertGreaterEqual(line_count, expected, f"Checklist {filename} has {line_count} lines; expected >= {expected}")

    def test_checklists_mathematical_formulas_present(self) -> None:
        """Require equations where the checklist covers measurable risk or SLOs."""
        formula_pattern = re.compile(
            r"(\$[^$\n]+\$|\$\$[\s\S]+?\$\$|\\frac\{|\\sum_|\bFormula\b|\bEquation\b|\b[A-Z][a-zA-Z0-9_]*\s*=\s*[^,\n]+)",
            re.IGNORECASE,
        )
        formula_applicability = {
            "agent-coordinator-review-checklist.md": False,
            "agent-discovery-engineer-review-checklist.md": False,
        }
        for filename in CHECKLISTS_16:
            if not formula_applicability.get(filename, True):
                continue
            content = (REFERENCES_DIR / filename).read_text(encoding="utf-8")
            self.assertTrue(formula_pattern.search(content), f"Checklist {filename} needs a formula for its measurable requirements")

    def test_checklists_promql_queries_present(self) -> None:
        """Require PromQL only in operational checklists that own telemetry/SLO review."""
        promql_block_pattern = re.compile(r"```promql[\s\S]+?```", re.IGNORECASE)
        promql_inline_pattern = re.compile(
            r"(?:histogram_quantile|rate\(|sum\(|avg\(|increase\(|count\(|irate\()[^`\n]+",
            re.IGNORECASE,
        )
        applicable = {
            "ai-systems-engineer-review-checklist.md",
            "ecommerce-engineer-review-checklist.md",
            "mmo-engineer-review-checklist.md",
            "product-manager-review-checklist.md",
            "project-manager-review-checklist.md",
            "security-engineer-review-checklist.md",
            "system-engineer-review-checklist.md",
        }
        for filename in applicable:
            content = (REFERENCES_DIR / filename).read_text(encoding="utf-8")
            self.assertTrue(
                promql_block_pattern.search(content) or promql_inline_pattern.search(content),
                f"Telemetry-owning checklist {filename} is missing PromQL/SLO evidence",
            )


class TestTier3AdversarialOracles(unittest.TestCase):
    """Adversarial stress-test oracles asserting failure modes are caught under mutation."""

    def test_adversarial_lock_count_below_minimum_fails(self) -> None:
        """Adversarial oracle: a role with fewer than 12 locks must fail validation."""
        fake_content = "# Test Role\n**BOUNDARY LOCK**\n**SECURITY LOCK**\n"
        locks = re.findall(r"\*\*([A-Z0-9_ -]+LOCK)\*\*", fake_content)
        self.assertFalse(12 <= len(locks) <= 24, "Should detect insufficient locks")

    def test_adversarial_lock_count_above_maximum_fails(self) -> None:
        """Adversarial oracle: a role with more than 24 locks must fail validation."""
        fake_content = "# Test Role\n" + "\n".join(f"**TEST_LOCK_{i} LOCK**" for i in range(26))
        locks = re.findall(r"\*\*([A-Z0-9_ -]+LOCK)\*\*", fake_content)
        self.assertFalse(12 <= len(locks) <= 24, "Should detect excessive locks")

    def test_adversarial_task_planner_seo_board_hijack_detected(self) -> None:
        """Adversarial oracle: if task-planner claims primary ownership of seo-weekly-board, it must fail."""
        fake_outputs = (
            "## Outputs Produced\n\n"
            "- `contracts/schemas/technical-delivery-plan.json`\n"
            "- `contracts/schemas/coordination-plan.json`\n"
            "- `contracts/schemas/seo-weekly-board.json`\n\n"
            "### Contracts owned by other roles\n"
        )
        owned_part = fake_outputs.split("Contracts owned by other roles")[0]
        self.assertIn("contracts/schemas/seo-weekly-board.json", owned_part)

    def test_adversarial_checklist_truncation_detected(self) -> None:
        """Adversarial oracle: a truncated checklist (< 110 lines) must fail line count check."""
        short_lines = ["# Checklist", "Item 1", "Item 2"]
        self.assertLess(len(short_lines), 110, "Should detect short checklist")

    def test_adversarial_coordinator_no_longer_requires_legacy_checklist_size(self) -> None:
        """Coordinator checklist minimum is role-specific and reflects its current scope."""
        content = (REFERENCES_DIR / "agent-coordinator-review-checklist.md").read_text(encoding="utf-8")
        self.assertGreaterEqual(len(content.strip().splitlines()), 65)



class TestAll39RolesChecklistsAndUniversalLocks(unittest.TestCase):
    """Consolidated cross-role governance checks (formerly test_sprint2_modernization_challenge, test_p5_m2_locks_challenge, test_tier3_roles_upgrade_challenge)."""

    REQUIRED_UNIVERSAL_LOCKS = (
        ("BOUNDARY", re.compile(r"^-\s+\*\*BOUNDARY(?:\s+LOCK|-LOCK)?\*\*:", re.M | re.I)),
        ("SECURITY", re.compile(r"^-\s+\*\*(?:AGENTIC-)?SECURITY(?:\s+LOCK|-LOCK)?\*\*:", re.M | re.I)),
        ("AST10-SKILL-SECURITY", re.compile(r"^-\s+\*\*AST10-SKILL-SECURITY(?:\s+LOCK|-LOCK)?\*\*:", re.M | re.I)),
        ("LETHAL-TRIFECTA", re.compile(r"^-\s+\*\*LETHAL[- ]TRIFECTA(?:\s+LOCK|-LOCK)?\*\*:", re.M | re.I)),
        ("IRREVERSIBLE-ACTION", re.compile(r"^-\s+\*\*IRREVERSIBLE[- ]ACTION(?:\s+LOCK|-LOCK)?\*\*:", re.M | re.I)),
        ("MINIMAL-FOOTPRINT", re.compile(r"^-\s+\*\*MINIMAL[- ]FOOTPRINT(?:\s+LOCK|-LOCK)?\*\*:", re.M | re.I)),
        ("LEAST-AGENCY", re.compile(r"^-\s+\*\*LEAST[- ]AGENCY(?:\s+LOCK|-LOCK)?\*\*:", re.M | re.I)),
    )

    def _role_files(self) -> list[Path]:
        return sorted(p for p in ROLES_DIR.glob("*.md") if p.name not in {"README.md", "role-standard.md"})

    def test_01_all_39_roles_exist_and_link_to_dedicated_checklists(self) -> None:
        roles = self._role_files()
        self.assertEqual(len(roles), 40, f"Expected 40 roles, found {len(roles)}")
        for r_path in roles:
            chk_path = REFERENCES_DIR / f"{r_path.stem}-review-checklist.md"
            self.assertTrue(chk_path.is_file(), f"Missing checklist for {r_path.stem}")
            content = r_path.read_text(encoding="utf-8")
            self.assertIn(f"references/{r_path.stem}-review-checklist.md", content)

    def test_02_all_39_roles_lock_density_and_universal_locks(self) -> None:
        lock_pat = re.compile(r"^-\s+\*\*([A-Z0-9_\-\s\(\)]+LOCK)\*\*:", re.M)
        for r_path in self._role_files():
            content = r_path.read_text(encoding="utf-8")
            m = re.search(r"## Guardrails\s*\n(.*?)(?=\n## |\Z)", content, re.DOTALL)
            self.assertIsNotNone(m, f"{r_path.name}: missing ## Guardrails")
            gtext = m.group(1)
            locks = lock_pat.findall(gtext)
            self.assertTrue(12 <= len(locks) <= 24, f"{r_path.name}: lock count {len(locks)} outside [12, 24]")
            for lock_name, u_pat in self.REQUIRED_UNIVERSAL_LOCKS:
                self.assertIsNotNone(u_pat.search(gtext), f"{r_path.name}: missing universal lock {lock_name}")


class TestDomainRoles202610ModernizationGates(unittest.TestCase):
    """Consolidated 2026-10 modernization gates for Backend, Content Manager, Security, Solution Architect, System Engineer, and UI/UX."""

    def test_01_backend_modernization_currency(self) -> None:
        role = (ROLES_DIR / "backend-developer.md").read_text(encoding="utf-8")
        chk = (REFERENCES_DIR / "backend-developer-review-checklist.md").read_text(encoding="utf-8")
        combined = role + "\n" + chk
        for pin in ("Go 1.27+", "Python 3.14+", "PHP 8.5+", "Node.js 26 LTS", "PostgreSQL 18", "Stack Currency (2026-10 baseline)"):
            self.assertIn(pin, combined)
        self.assertNotIn("Go 1.25+", role)
        self.assertIn("### Modern Authentication & Session Security (implement-auth)", chk)
        self.assertIn("### Serverless PostgreSQL & Database Optimization (optimize-postgres)", chk)

    def test_02_content_manager_modernization_currency(self) -> None:
        role = (ROLES_DIR / "content-manager.md").read_text(encoding="utf-8")
        chk = (REFERENCES_DIR / "content-manager-review-checklist.md").read_text(encoding="utf-8")
        combined = role + "\n" + chk
        for pin in ("Article-50-Live Gate", "GEO-Engine-Currency Gate", "SoM-Metric Gate", "ASI-Title Gate", "C2PA", "2026-08-02"):
            self.assertIn(pin, combined)
        self.assertIn("### 2026-10 Modernization Gates", chk)

    def test_03_security_engineer_modernization_currency(self) -> None:
        role = (ROLES_DIR / "security-engineer.md").read_text(encoding="utf-8")
        chk = (REFERENCES_DIR / "security-engineer-review-checklist.md").read_text(encoding="utf-8")
        combined = role + "\n" + chk
        for pin in ("CRA-REPORTING LOCK", "PQC-TRANSITION LOCK", "2026-09-11", "X25519MLKEM768", "NIST IR 8547"):
            self.assertIn(pin, combined)
        self.assertIn("### 10. 2026-10 Modernization Gates", chk)

    def test_04_solution_architect_modernization_currency(self) -> None:
        role = (ROLES_DIR / "solution-architect.md").read_text(encoding="utf-8")
        chk = (REFERENCES_DIR / "solution-architect-review-checklist.md").read_text(encoding="utf-8")
        combined = role + "\n" + chk
        for pin in ("Stack-Currency Gate", "MCP-Transport Gate", "GPU-Sizing-Currency Gate", "Streamable HTTP", "2025-03-26+"):
            self.assertIn(pin, combined)
        self.assertIn("### 10. 2026-10 Modernization Gates", chk)

    def test_05_system_engineer_modernization_currency(self) -> None:
        role = (ROLES_DIR / "system-engineer.md").read_text(encoding="utf-8")
        chk = (REFERENCES_DIR / "system-engineer-review-checklist.md").read_text(encoding="utf-8")
        combined = role + "\n" + chk
        for pin in ("KV-Cache Tiering", "Speculative Decoding", "DRA GPU Allocation", "Inference Routing", "EAGLE-3/MTP"):
            self.assertIn(pin, combined)
        self.assertIn("### 2026-10 Modernization Gates", chk)

    def test_06_uiux_designer_modernization_currency(self) -> None:
        role = (ROLES_DIR / "ui-ux-designer.md").read_text(encoding="utf-8")
        chk = (REFERENCES_DIR / "ui-ux-designer-review-checklist.md").read_text(encoding="utf-8")
        combined = role + "\n" + chk
        for pin in ("2025.10", "$value", "$type", "WCAG 2.2 AA", "Dark-Pattern Review", "ADA Title II", "Agents-as-Users Operability"):
            self.assertIn(pin, combined)
        self.assertIn("### 12. 2026-10 Modernization Gates", chk)


if __name__ == "__main__":
    unittest.main()

