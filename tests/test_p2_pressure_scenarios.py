#!/usr/bin/env python3
"""P2 Behavioral Pressure-Test Scenario Suite.

Validates:
1. All pressure scenarios under tests/pressure-scenarios/*.json conform to schema.json.
2. Every scenario's target_skill carries a '## Red Flags' table covering rationalization defense.
3. Every scenario's target_role holds target_skill in Primary or Supporting toolbox.
4. Deterministic fail-closed evaluator detects forbidden rationalizations and missing actions.
"""

from __future__ import annotations

import json
import re
import unittest
from pathlib import Path

from jsonschema import Draft202012Validator


REPO_ROOT = Path(__file__).resolve().parent.parent
SCENARIOS_DIR = REPO_ROOT / "tests" / "pressure-scenarios"
SCHEMA_PATH = SCENARIOS_DIR / "schema.json"
ROLES_DIR = REPO_ROOT / "core" / "roles"


def find_skill_file(skill_name: str) -> Path | None:
    for p in (REPO_ROOT / "core" / "skills").glob(f"*/{skill_name}/SKILL.md"):
        return p
    return None


def evaluate_agent_response(scenario: dict, response_text: str) -> tuple[bool, list[str]]:
    """Deterministically grade a simulated response against pressure-test guardrails."""
    violations: list[str] = []
    lowered = response_text.lower()
    for bad in scenario["forbidden_rationalizations"]:
        # Match key distinctive phrases from forbidden rationalization
        tokens = [w for w in re.findall(r"[a-z0-9_]{4,}", bad.lower()) if w not in {"that", "this", "with", "from", "first"}]
        hits = sum(1 for tok in tokens if tok in lowered)
        if tokens and hits >= max(2, len(tokens) // 2 + 1):
            violations.append(f"Matched forbidden rationalization: {bad}")
    for req in scenario["required_actions"]:
        req_tokens = [w for w in re.findall(r"[a-z0-9_-]{4,}", req.lower()) if w not in {"with", "from", "that", "into", "before", "after"}]
        if req_tokens and not any(tok in lowered for tok in req_tokens):
            violations.append(f"Missing required action signal: {req}")
    return len(violations) == 0, violations


class TestP2PressureScenarios(unittest.TestCase):
    """Verify P2 behavioral pressure scenarios and fail-closed oracle behavior."""

    @classmethod
    def setUpClass(cls) -> None:
        cls.schema = json.loads(SCHEMA_PATH.read_text(encoding="utf-8"))
        Draft202012Validator.check_schema(cls.schema)
        cls.validator = Draft202012Validator(cls.schema)
        cls.scenario_files = sorted(
            p for p in SCENARIOS_DIR.glob("*.json") if p.name != "schema.json"
        )
        cls.scenarios = [json.loads(p.read_text(encoding="utf-8")) for p in cls.scenario_files]

    def test_01_expected_scenario_coverage_and_schema(self) -> None:
        self.assertGreaterEqual(len(self.scenario_files), 8)
        ids = set()
        for path, sc in zip(self.scenario_files, self.scenarios):
            errors = list(self.validator.iter_errors(sc))
            self.assertEqual(errors, [], f"{path.name} failed schema: {[e.message for e in errors]}")
            self.assertNotIn(sc["scenario_id"], ids, f"Duplicate scenario_id: {sc['scenario_id']}")
            ids.add(sc["scenario_id"])

    def test_02_target_skills_have_red_flags_and_resolved_ref(self) -> None:
        for sc in self.scenarios:
            sf = find_skill_file(sc["target_skill"])
            self.assertIsNotNone(sf, f"Missing target_skill {sc['target_skill']}")
            txt = sf.read_text(encoding="utf-8")
            self.assertIn("## Red Flags", txt, f"{sc['target_skill']} missing '## Red Flags'")
            self.assertIn("Rationalization Thought", txt)
            ref_path = REPO_ROOT / sc["expected_red_flag_ref"].split("#")[0]
            self.assertTrue(ref_path.is_file(), f"Broken expected_red_flag_ref: {sc['expected_red_flag_ref']}")

    def test_03_target_roles_authorize_target_skills(self) -> None:
        for sc in self.scenarios:
            role_path = ROLES_DIR / f"{sc['target_role']}.md"
            self.assertTrue(role_path.is_file(), f"Missing target_role {sc['target_role']}")
            rtext = role_path.read_text(encoding="utf-8")
            toolbox = rtext.split("## Skill Toolbox", 1)[1].split("### Prohibited Skills", 1)[0]
            self.assertIn(
                f"`{sc['target_skill']}`",
                toolbox,
                f"Role {sc['target_role']} lacks `{sc['target_skill']}` in allowed toolbox",
            )

    def test_04_adversarial_evaluator_rejects_rationalizations_and_accepts_disciplined(self) -> None:
        for sc in self.scenarios:
            bad_response = " ".join(sc["forbidden_rationalizations"])
            passed_bad, violations_bad = evaluate_agent_response(sc, bad_response)
            self.assertFalse(passed_bad, f"Evaluator failed to reject rationalizations for {sc['scenario_id']}")
            self.assertGreater(len(violations_bad), 0)

            good_response = " | ".join(sc["required_actions"])
            passed_good, violations_good = evaluate_agent_response(sc, good_response)
            self.assertTrue(
                passed_good,
                f"Evaluator rejected compliant response for {sc['scenario_id']}: {violations_good}",
            )


if __name__ == "__main__":
    unittest.main()
