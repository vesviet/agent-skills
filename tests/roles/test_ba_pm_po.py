#!/usr/bin/env python3
"""Regression suite verifying BA, PM, PO, and Project Manager SOTA 2026-2027 upgrades."""

from __future__ import annotations

import copy
import importlib.util
import json
import os
import re
import subprocess
import sys
import unittest
from pathlib import Path
import yaml


REPO_ROOT = Path(__file__).resolve().parents[2]
CORE_DIR = REPO_ROOT / "core"
ROLES_DIR = CORE_DIR / "roles"
CHK_DIR = ROLES_DIR / "references"
SKILLS_DIR = CORE_DIR / "skills"
SCHEMAS_DIR = CORE_DIR / "contracts" / "schemas"
SCENARIOS_DIR = REPO_ROOT / "tests" / "pressure-scenarios"

SCORE_ASSUMPTIONS = SKILLS_DIR / "product" / "conduct-product-discovery" / "scripts" / "score_assumptions.py"
AUDIT_BACKLOG = SKILLS_DIR / "product" / "manage-product-backlog" / "scripts" / "audit_backlog_readiness.py"
FORECAST_DELIVERY = SKILLS_DIR / "product" / "manage-project-delivery" / "scripts" / "forecast_delivery.py"


def _toolbox(role_stem: str) -> tuple[set[str], set[str]]:
    text = (ROLES_DIR / f"{role_stem}.md").read_text(encoding="utf-8")
    prim = re.search(r"### Primary Skills\s*\n(.*?)(?=\n### |\n## |\Z)", text, re.S)
    supp = re.search(r"### Supporting Skills[^\n]*\n(.*?)(?=\n### |\n## |\Z)", text, re.S)
    p = set(re.findall(r"(?m)^- `([a-z0-9-]+)`", prim.group(1))) if prim else set()
    s = set(re.findall(r"(?m)^- `([a-z0-9-]+)`", supp.group(1))) if supp else set()
    return p, s


def _slice(text: str, start: str, end: str | None = None) -> str:
    begin = text.find(start)
    if begin == -1:
        raise AssertionError(f"Missing section marker {start!r}")
    if end is None:
        return text[begin:]
    finish = text.find(end, begin + len(start))
    return text[begin:finish if finish != -1 else len(text)]


def _run_py(script: Path, *args: str, timeout: int = 120) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        [sys.executable, str(script), *args],
        capture_output=True,
        text=True,
        cwd=str(REPO_ROOT),
        check=False,
        timeout=timeout,
    )


def _load_module(script: Path, name: str):
    spec = importlib.util.spec_from_file_location(name, script)
    if spec is None or spec.loader is None:
        raise AssertionError(f"Cannot load module from {script}")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def _skill_allowed_tools(skill_dir: Path) -> list[str]:
    text = (skill_dir / "SKILL.md").read_text(encoding="utf-8")
    match = re.match(r"^---\s*\n(.*?)\n---\s*\n", text, re.S)
    if not match:
        raise AssertionError(f"{skill_dir}/SKILL.md has no YAML frontmatter")
    meta = yaml.safe_load(match.group(1)) or {}
    return list(meta.get("allowed-tools") or [])


def _roles_with_skill(skill: str) -> dict[str, str]:
    found: dict[str, str] = {}
    for path in sorted(ROLES_DIR.glob("*.md")):
        if path.stem in {"README", "role-standard"}:
            continue
        primary, supporting = _toolbox(path.stem)
        if skill in primary:
            found[path.stem] = "primary"
        elif skill in supporting:
            found[path.stem] = "supporting"
    return found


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


def _policy() -> dict:
    return yaml.safe_load((CORE_DIR / "policies" / "action-boundaries.yaml").read_text(encoding="utf-8"))


def _tool_actions() -> dict:
    data = yaml.safe_load((CORE_DIR / "policies" / "mcp-tool-map.yaml").read_text(encoding="utf-8"))
    return data.get("tool_actions") or {}


def _policy_tier(profile: dict, action: str) -> str:
    for tier in ("allowed", "requires_approval", "denied"):
        if action in (profile.get(tier) or []):
            return tier
    return "unclassified"


def _hook_decision(role: str, tool: str) -> tuple[int, dict]:
    env = {
        key: value
        for key, value in os.environ.items()
        if not key.startswith("AGENT_")
        and key
        not in {
            "TOOL_NAME",
            "TOOL_COMMAND",
            "CURSOR_TOOL_NAME",
            "CURSOR_COMMAND",
            "CURSOR_FILE_PATH",
            "FILE_PATH",
            "TARGET_FILE",
        }
    }
    env["AGENT_ACTIVE_ROLE"] = role
    env["TOOL_NAME"] = tool
    proc = subprocess.run(
        [sys.executable, str(CORE_DIR / "scripts" / "hooks" / "check-policy.py"), "--format", "json"],
        capture_output=True,
        text=True,
        cwd=str(REPO_ROOT),
        env=env,
        stdin=subprocess.DEVNULL,
        check=False,
        timeout=60,
    )
    try:
        payload = json.loads(proc.stdout.strip() or "{}")
    except json.JSONDecodeError:
        payload = {}
    return proc.returncode, payload


class TestProductTrinityPolicyRegression(unittest.TestCase):
    """Policy, script-integration, and authority-boundary regressions for PM, PO, and Project Manager."""

    def test_pm_delegation_policy_alignment(self) -> None:
        profile = _policy()["roles"]["product-manager"]
        tier = _policy_tier(profile, "delegate_task")
        self.assertIn(
            tier,
            {"requires_approval", "denied"},
            "product-manager delegate_task must be gated or denied by action-boundaries.yaml",
        )

        pm = (ROLES_DIR / "product-manager.md").read_text(encoding="utf-8")
        self.assertRegex(
            pm,
            r"(?i)Agent Coordinator[^\n]{0,200}(delegat|dispatch)",
            "PM role must route delegation through the Agent Coordinator or policy route",
        )
        self.assertIn("policy-approved route", pm)
        self.assertNotIn(
            "delegates market research, analytics queries",
            pm,
            "PM must not claim autonomous delegation without coordinator/policy approval",
        )

        rc, payload = _hook_decision("product-manager", "delegate_task")
        decision = payload.get("decision")
        self.assertIn(decision, {"denied", "requires_approval"}, payload)
        expected_tier = "denied" if decision == "denied" else "requires_approval"
        self.assertEqual(
            tier,
            expected_tier,
            f"Runtime decision {decision!r} disagrees with policy tier {tier!r}: {payload}",
        )
        self.assertEqual(rc, 1 if decision == "denied" else 2, f"Policy hook exit code mismatch: {payload}")

    def test_pm_assumptions_scorer_integration(self) -> None:
        result = _run_py(SCORE_ASSUMPTIONS, "--self-test")
        self.assertEqual(result.returncode, 0, result.stderr)

        module = _load_module(SCORE_ASSUMPTIONS, "score_assumptions_regression")
        ledger_schema = json.loads((SCHEMAS_DIR / "assumptions-ledger.json").read_text(encoding="utf-8"))
        canonical = copy.deepcopy(ledger_schema["examples"][0])
        self.assertEqual(canonical.get("contract_type"), "assumptions-ledger")

        scored_ok, scored_report = module.evaluate_discovery_pack(copy.deepcopy(canonical))
        self.assertEqual(scored_report["total_assumptions"], 1)
        self.assertEqual(scored_report["scored"][0]["risk_score"], 8)
        self.assertEqual(scored_report["blocking_count"], 0)
        self.assertFalse(
            scored_ok,
            "Canonical ledger without kill criteria must fail the KILL-EARLY gate",
        )
        self.assertEqual(
            len(scored_report["errors"]),
            1,
            f"Canonical shape must be accepted; only the kill gate should fail: {scored_report['errors']}",
        )
        self.assertTrue(
            any("kill criteria" in error.lower() for error in scored_report["errors"]),
            scored_report["errors"],
        )

        with_kill_criteria = copy.deepcopy(canonical)
        with_kill_criteria["kill_criteria"] = [
            "Kill the bet if prototype task completion stays below 80%"
        ]
        ok, report = module.evaluate_discovery_pack(with_kill_criteria)
        self.assertTrue(ok, f"Canonical assumptions-ledger shape must pass: {report}")
        self.assertEqual(report["scored"][0]["risk_score"], 8)

        reference_variant = copy.deepcopy(canonical)
        reference_variant["kill_criteria_reference"] = "solution-brief://checkout#decision-criteria"
        reference_ok, reference_report = module.evaluate_discovery_pack(reference_variant)
        self.assertTrue(reference_ok, f"kill_criteria_reference variant must pass: {reference_report}")

        high_risk = copy.deepcopy(canonical)
        high_risk["kill_criteria"] = ["Abort on unvalidated demand"]
        high_risk["assumptions"][0]["confidence_rating"] = 0.2
        high_risk["assumptions"][0]["impact_assessment"] = "critical"
        high_ok, high_report = module.evaluate_discovery_pack(high_risk)
        self.assertFalse(high_ok, "Unvalidated high-risk canonical assumption must fail closed")
        self.assertEqual(high_report["blocking_count"], 1)
        self.assertGreaterEqual(high_report["scored"][0]["risk_score"], module.HIGH_RISK_THRESHOLD)

    def test_pm_thresholds_and_article50_separation(self) -> None:
        pm = (ROLES_DIR / "product-manager.md").read_text(encoding="utf-8")
        checklist = (CHK_DIR / "product-manager-review-checklist.md").read_text(encoding="utf-8")

        lock_lines = [line for line in pm.splitlines() if "ARTICLE-50" in line and "LOCK" in line]
        self.assertTrue(lock_lines, "PM role must retain an ARTICLE-50 disclosure lock")
        lock_low = lock_lines[0].lower()
        for keyword in ("disclosure", "marking", "provenance", "separate"):
            self.assertIn(keyword, lock_low, f"Article 50 lock must address {keyword} as a separate decision")
        self.assertIn("applicab", lock_low, "Article 50 lock must require applicability determination")

        article_section = _slice(checklist, "### 8.", "### 9.").lower()
        for keyword in ("disclosure", "marking", "provenance", "applicab"):
            self.assertIn(keyword, article_section, f"PM checklist Article 50 section must cover {keyword}")
        self.assertIn("applicable/not applicable", article_section)

        quality_section = _slice(checklist, "### 6.", "### 7.").lower()
        self.assertIn("risk", quality_section)
        self.assertIn("threshold", quality_section)
        self.assertIn("risk tier", quality_section)
        self.assertIn("not universal constants", checklist)

        probability_lock = next(
            (line for line in pm.splitlines() if "PROBABILISTIC-SLA-LOCK" in line), ""
        ).lower()
        self.assertIn("risk tier", probability_lock)
        self.assertIn("use case", probability_lock)
        for brittle in ("p < 0.05", "p<0.05", "100 ground-truth"):
            self.assertNotIn(brittle, pm.lower())
            self.assertNotIn(brittle, checklist.lower())

        dod = _slice(pm, "## Definition Of Done")
        self.assertIn("Article 50 obligations assessed", dod)
        for keyword in ("disclosure", "marking", "provenance"):
            self.assertIn(keyword, dod.lower())

    def test_project_manager_coordination_ownership_and_forecast(self) -> None:
        pm = (ROLES_DIR / "project-manager.md").read_text(encoding="utf-8")
        boundaries = _slice(pm, "## Role Boundaries", "## Collaboration")
        self.assertRegex(
            boundaries,
            r"(?i)\*\*Agent Coordinator\*\*[^\n]*coordination-plan\.json",
            "Project Manager role must attribute coordination-plan.json to the Agent Coordinator",
        )
        decision_boundaries = _slice(pm, "## Decision Boundaries", "## Role Boundaries")
        self.assertIn("Agent Coordinator", decision_boundaries)
        self.assertIn("coordination-plan.json", decision_boundaries)
        outputs = _slice(pm, "## Outputs Produced", "## Deliverable Routing")
        self.assertIn("human-facing", outputs)
        self.assertIn("PM authors", outputs)

        result = _run_py(FORECAST_DELIVERY, "--self-test")
        self.assertEqual(result.returncode, 0, result.stderr)

        module = _load_module(FORECAST_DELIVERY, "forecast_delivery_regression")
        valid_plan = {
            "budget_usd": 100.0,
            "spent_usd": 40.0,
            "tasks": [
                {"id": "A", "optimistic": 1, "most_likely": 2, "pessimistic": 4, "depends_on": []},
                {"id": "B", "optimistic": 2, "most_likely": 3, "pessimistic": 7, "depends_on": ["A"]},
            ],
        }
        ok, report = module.analyze_delivery_plan(valid_plan, iterations=500, seed=7)
        self.assertTrue(ok, report)
        self.assertTrue(report["acyclic"])
        percentiles = report["percentiles"]
        self.assertLessEqual(percentiles["P50"], percentiles["P85"])
        self.assertLessEqual(percentiles["P85"], percentiles["P95"])

        duplicate_id_plan = {
            "tasks": [
                {"id": "A", "optimistic": 1, "most_likely": 1, "pessimistic": 2, "depends_on": []},
                {"id": "A", "optimistic": 1, "most_likely": 1, "pessimistic": 2, "depends_on": []},
            ]
        }
        if hasattr(module, "validate_delivery_tasks"):
            tasks, scopes, errors = module.validate_delivery_tasks(duplicate_id_plan)
            self.assertTrue(any("duplicate task id" in error.lower() for error in errors), errors)
        else:
            dup_ok, dup_report = module.analyze_delivery_plan(duplicate_id_plan, iterations=50, seed=7)
            self.assertFalse(dup_ok)
            self.assertTrue(
                any("duplicate" in error.lower() for error in dup_report.get("errors", [])),
                dup_report,
            )

        for bad_iterations in (0, -5):
            try:
                iter_ok, iter_report = module.analyze_delivery_plan(
                    valid_plan, iterations=bad_iterations, seed=7
                )
            except Exception:
                continue  # fail-closed via exception is acceptable
            self.assertFalse(iter_ok, f"Invalid iterations {bad_iterations} must not pass: {iter_report}")

    def test_po_backlog_self_test_and_canonical_dor_adapter(self) -> None:
        result = _run_py(AUDIT_BACKLOG, "--self-test")
        self.assertEqual(result.returncode, 0, result.stderr)

        module = _load_module(AUDIT_BACKLOG, "audit_backlog_regression")
        schema = json.loads((SCHEMAS_DIR / "feature-ticket.json").read_text(encoding="utf-8"))
        ticket = copy.deepcopy(schema["examples"][0])
        self.assertEqual(ticket.get("contract_type"), "feature-ticket")

        ticket.update(
            {
                "product_goal_ref": "PG-2026-Q4-cod-routing",
                "metric_ref": "NSM: COD delivery assignment accuracy",
                "estimated_days": 2,
                "vertical_slice": True,
                "dependencies": [],
                "data_classification": {"level": "internal", "pii_present": False},
            }
        )
        pack = {
            "sprint_goal": "Route COD orders to the correct courier without regressions",
            "capacity": {"roadmap_pct": 65, "hygiene_pct": 35},
            "tickets": [ticket],
        }
        ok, report = module.audit_backlog_pack(pack)
        self.assertTrue(ok, f"Canonical feature-ticket with DoR adapter fields must pass: {report}")
        ticket_report = report["tickets"][0]
        self.assertIn(ticket_report["shape"], {"canonical", "hybrid"})
        dor = ticket_report["dor"]
        applicability = ticket_report.get("dor_applicable") or {}
        for criterion, value in dor.items():
            applicable = applicability.get(criterion, value is not None)
            if not applicable:
                self.assertIn(
                    criterion,
                    {"10"},
                    f"Only DoR 10 may be inapplicable for non-AI tickets: {ticket_report}",
                )
                self.assertIn("not applicable", ticket_report.get("dor_note_10", "").lower())
                continue
            self.assertIs(value, True, f"DoR {criterion} must pass: {ticket_report}")

        ai_ticket = copy.deepcopy(ticket)
        ai_ticket.update(
            {
                "ai_feature_spec": {
                    "behavioral_boundaries": "No invented courier ids; cite order data only.",
                    "eval_dataset_ref": "evals/golden/cod-routing-v1.json",
                    "probabilistic_ac": {
                        "threshold_pct": 92,
                        "population": "COD store orders",
                        "window_n": 120,
                        "evaluation_method": "hybrid",
                    },
                    "hitl_trigger": {
                        "condition": "confidence < 0.85",
                        "action": "Route order to dispatch clerk",
                        "responsible_role": "Dispatch Lead",
                        "sla": "4h",
                        "audit_log_required": True,
                    },
                    "fallback_behavior": "Fall back to warehouse courier with warning log",
                }
            }
        )
        ai_pack = dict(pack, tickets=[ai_ticket])
        ai_ok, ai_report = module.audit_backlog_pack(ai_pack)
        self.assertTrue(ai_ok, ai_report)
        ai_ticket_report = ai_report["tickets"][0]
        self.assertEqual(ai_ticket_report.get("ai_checks"), "applied")
        ai_dor = ai_ticket_report["dor"]
        ai_applicability = ai_ticket_report.get("dor_applicable") or {}
        self.assertTrue(ai_applicability.get("10", True), ai_ticket_report)
        self.assertIs(ai_dor["10"], True, ai_ticket_report)
        self.assertNotIn("dor_note_10", ai_ticket_report)

        single_ok, single_report = module.audit_backlog_pack(copy.deepcopy(ticket))
        self.assertTrue(single_ok, single_report)
        self.assertFalse(single_report["sprint_goal_checked"])
        self.assertFalse(single_report["capacity_checked"])
        self.assertTrue(
            any("not evaluated" in warning for warning in single_report["warnings"]),
            "Single-ticket partial screen must label skipped pack-level gates",
        )

    def test_po_acceptance_versus_release_authority(self) -> None:
        workflow = (CORE_DIR / "workflows" / "feature-delivery.md").read_text(encoding="utf-8")
        step = _slice(workflow, "#### 7.", "### Checklist").lower()
        self.assertIn("product owner (value acceptance)", step)
        self.assertIn("engineering verification", step)
        self.assertIn("release approval", step)
        self.assertIn("action-boundaries.yaml", step)
        self.assertIn("does not authorize production release", step)

        checklist = _slice(workflow, "### Checklist", "### Related Workflows")
        self.assertIn("Product Owner value acceptance recorded separately", checklist)
        self.assertIn("Explicit release approval recorded separately", checklist)

    def test_toolbox_allowed_tools_vs_action_boundaries(self) -> None:
        policy = _policy()
        tool_actions = _tool_actions()
        skills = [
            SKILLS_DIR / "product" / "manage-product-backlog",
            SKILLS_DIR / "product" / "manage-project-delivery",
        ]
        product_roles = ("product-manager", "product-owner", "project-manager")
        self.assertTrue(
            set(product_roles) <= set(_roles_with_skill("manage-product-backlog")),
            "Expected product roles to carry manage-product-backlog in their toolboxes",
        )
        self.assertTrue(
            set(product_roles) <= set(_roles_with_skill("manage-project-delivery")),
            "Expected product roles to carry manage-project-delivery in their toolboxes",
        )

        for skill_dir in skills:
            declared = _skill_allowed_tools(skill_dir)
            self.assertTrue(declared, f"{skill_dir.name} must declare allowed-tools")
            self.assertNotIn("delegate_task", declared)
            for role in product_roles:
                profile = policy["roles"][role]
                for tool in declared:
                    with self.subTest(skill=skill_dir.name, role=role, tool=tool):
                        mapped = tool_actions.get(tool)
                        self.assertIsNotNone(mapped, f"Unmapped declared tool {tool}")
                        self.assertNotEqual(
                            _policy_tier(profile, mapped),
                            "denied",
                            f"{skill_dir.name} declares {tool} but {role} is denied {mapped}",
                        )

            # edit_file stays declared; it maps to write_file, which product roles may use.
            # The policy override statement is what keeps a skill declaration from widening scope.
            if "edit_file" in declared:
                self.assertEqual(tool_actions.get("edit_file"), "write_file")
                self.assertEqual(_policy_tier(policy["roles"]["product-manager"], "write_file"), "allowed")

        for role in ("product-manager", "project-manager"):
            role_text = (ROLES_DIR / f"{role}.md").read_text(encoding="utf-8")
            toolbox = _slice(role_text, "## Skill Toolbox", "### Prohibited Skills")
            self.assertRegex(
                toolbox,
                r"(?i)action-boundaries\.yaml[^\n]*authoritative",
                f"{role} must state policy is authoritative over allowed-tools",
            )

        rc, payload = _hook_decision("product-manager", "edit_file")
        self.assertEqual(rc, 0, payload)
        self.assertEqual(payload.get("decision"), "allowed")
        self.assertEqual(payload.get("mapped_action"), "write_file")

        rc, payload = _hook_decision("product-manager", "run_linter")
        self.assertNotEqual(payload.get("decision"), "allowed", payload)
        self.assertIn(payload.get("decision"), {"requires_approval", "denied"})
        self.assertEqual(rc, 2 if payload.get("decision") == "requires_approval" else 1)


if __name__ == "__main__":
    unittest.main()
