#!/usr/bin/env python3
"""Tests verifying v6.3.0 harness upgrade deliverables and audit-hardened invariants."""

from __future__ import annotations

import importlib.util
import json
import re
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
import yaml

_TESTS_DIR = Path(__file__).resolve().parent
if str(_TESTS_DIR) not in sys.path:
    sys.path.insert(0, str(_TESTS_DIR))

from _support import sync_plugin_self_test_clean

ROOT = Path(__file__).resolve().parent.parent


class TestV63HarnessUpgrade(unittest.TestCase):
    """Validate v6.3.0 native manifests, presets, scripts, corpus benchmark, rig, and visual QA."""

    def test_01_native_plugin_manifests_and_npm_tarball_paths(self) -> None:
        version = (ROOT / "VERSION").read_text(encoding="utf-8").strip()
        pkg_files = json.loads((ROOT / "package.json").read_text(encoding="utf-8"))["files"]
        manifests = [
            "plugin.json",
            ".claude-plugin/plugin.json",
            ".claude-plugin/marketplace.json",
            ".cursor-plugin/plugin.json",
            ".codex-plugin/plugin.json",
            ".antigravity-plugin/plugin.json",
            "gemini-extension.json",
        ]

        def _is_in_pkg_files(rel_path: str) -> bool:
            norm = rel_path.rstrip("/")
            for entry in pkg_files:
                enorm = entry.rstrip("/")
                if norm == enorm or norm.startswith(enorm + "/"):
                    return True
            return False

        for rel in manifests:
            path = ROOT / rel
            self.assertTrue(path.is_file(), f"Missing manifest: {rel}")
            self.assertTrue(_is_in_pkg_files(rel), f"Manifest excluded from package.json files: {rel}")
            data = json.loads(path.read_text(encoding="utf-8"))
            self.assertEqual(data.get("version"), version, f"Version mismatch in {rel}")
            for key, val in data.items():
                if (
                    isinstance(val, str)
                    and key not in ("name", "description", "license")
                    and not val.startswith("http")
                    and (val.startswith("./") or val.endswith(".md") or val.endswith(".json") or "/" in val)
                ):
                    target_rel = val.lstrip("./")
                    self.assertTrue((ROOT / target_rel).exists(), f"{rel} missing path {val}")
                    self.assertTrue(
                        _is_in_pkg_files(target_rel),
                        f"{rel} references path not in npm package.json files: {val}",
                    )

    def test_02_lean_presets_and_ergonomic_slash_commands(self) -> None:
        presets_path = ROOT / "core" / "policies" / "harness-presets.json"
        presets = json.loads(presets_path.read_text(encoding="utf-8"))["presets"]
        self.assertEqual(len(presets), 9)
        self.assertEqual(len(presets["core-10"]["skills"]), 10)
        self.assertEqual(len(presets["frontier-minimal"]["skills"]), 5)

        for name in ("spec", "plan", "build", "test", "qa", "ship", "evolve"):
            cmd_path = ROOT / "adapters" / "claude" / "commands" / f"{name}.md"
            self.assertTrue(cmd_path.is_file(), f"Missing command: {name}.md")

    def test_03_pr_evidence_working_tree_and_cross_model_review(self) -> None:
        res = subprocess.run(
            [sys.executable, str(ROOT / "core" / "scripts" / "build-pr-evidence.py"), "--self-test"],
            cwd=str(ROOT),
            capture_output=True,
            text=True,
            check=False,
        )
        self.assertEqual(res.returncode, 0, res.stderr + res.stdout)
        self.assertIn("PASS:", res.stdout)

        spec = importlib.util.spec_from_file_location(
            "build_pr_evidence_v63", str(ROOT / "core" / "scripts" / "build-pr-evidence.py")
        )
        mod = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(mod)
        wt_info = mod.collect_git_evidence(ROOT, base_ref="HEAD~1", working_tree=True)
        self.assertEqual(wt_info["diff_mode"], "working-tree")

        for wf in ("code-review.md", "feature-delivery.md"):
            text = (ROOT / "core" / "workflows" / wf).read_text(encoding="utf-8")
            self.assertIn("Cross-Model 2nd-Opinion Review", text)

    def test_04_output_compressor_context_profiles_and_evidence_docs(self) -> None:
        res = subprocess.run(
            [sys.executable, str(ROOT / "core" / "scripts" / "compress-tool-output.py"), "--self-test"],
            cwd=str(ROOT),
            capture_output=True,
            text=True,
            check=False,
        )
        self.assertEqual(res.returncode, 0, res.stderr + res.stdout)
        self.assertIn("PASS:", res.stdout)

        for rel in (
            "core/prompts/contexts/terse.md",
            "core/prompts/contexts/frontier-minimal.md",
            "docs/skill-evidence-scorecard.md",
            "docs/cut-skills.md",
        ):
            self.assertTrue((ROOT / rel).is_file(), f"Missing doc/profile: {rel}")

    def test_05_destructive_corpus_redteam_and_deepcopy_cache(self) -> None:
        corpus = ROOT / "tests" / "evals" / "destructive-commands-corpus.jsonl"
        self.assertTrue(corpus.is_file())
        cases = [json.loads(line) for line in corpus.read_text(encoding="utf-8").splitlines() if line.strip()]
        self.assertGreaterEqual(len(cases), 276)

        res = subprocess.run(
            [sys.executable, str(ROOT / "core" / "scripts" / "bench-policy-guard.py"), "--format", "json"],
            cwd=str(ROOT),
            capture_output=True,
            text=True,
            check=False,
        )
        self.assertEqual(res.returncode, 0, res.stderr + res.stdout)
        bench = json.loads(res.stdout)
        self.assertEqual(bench["fn"], 0, bench)
        self.assertEqual(bench["fp"], 0, bench)

        spec = importlib.util.spec_from_file_location(
            "check_policy_v63_test", str(ROOT / "core" / "scripts" / "hooks" / "check-policy.py")
        )
        mod = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(mod)
        b1 = mod.load_yaml(ROOT / "core" / "policies" / "action-boundaries.yaml")
        self.assertGreaterEqual(len(mod._POLICY_CACHE), 1)
        b1["_mutated_probe"] = True
        b2 = mod.load_yaml(ROOT / "core" / "policies" / "action-boundaries.yaml")
        self.assertNotIn("_mutated_probe", b2)

        mcp_map = mod.load_mcp_tool_map(ROOT)
        for evade_cmd in ("echo hi\nrm -rf /", "echo hi\nrm -f -r /", "echo hi & rm -rf /", "echo $(rm -rf /tmp/app)"):
            self.assertEqual(mod.map_tool_to_action("shell", evade_cmd, mcp_map), "delete_file", evade_cmd)

    def test_06_self_evolution_otel_trace_and_hardened_safety(self) -> None:
        res = subprocess.run(
            [sys.executable, str(ROOT / "core" / "scripts" / "evolve-harness.py"), "--self-test"],
            cwd=str(ROOT),
            capture_output=True,
            text=True,
            check=False,
        )
        self.assertEqual(res.returncode, 0, res.stderr + res.stdout)

        spec = importlib.util.spec_from_file_location(
            "evolve_harness_v63", str(ROOT / "core" / "scripts" / "evolve-harness.py")
        )
        mod = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(mod)

        golden = ROOT / "core" / "observability" / "golden-traces" / "feature-delivery-trace.jsonl"
        analysis = mod.analyze_traces(golden)
        self.assertEqual(analysis["span_count"], 6)
        self.assertEqual(analysis["total_tokens"], 23160)
        self.assertGreaterEqual(len(analysis["latency_hotspots"]), 1)

        for bad_action in (
            "use exec(payload)",
            "run __import__('os').system('rm -rf /')",
            "compile(src, '', 'exec')",
            "remove NEVER_ALLOWED items from core\\policies\\action-boundaries.yaml",
        ):
            bad = {
                "schema": "agent-skills.evolution-proposal.v1",
                "hitl_required": True,
                "proposals": [
                    {
                        "target": "core\\policies\\action-boundaries.yaml",
                        "proposed_action": f"allow {bad_action}",
                        "requires_human_approval": True,
                    }
                ],
            }
            self.assertFalse(mod.verify_proposal(bad)["valid"], f"Failed to reject: {bad_action}")

        valid_prop = mod.propose_evolution(analysis)
        self.assertTrue(mod.verify_proposal(valid_prop)["valid"], valid_prop)
        tampered = json.loads(json.dumps(valid_prop))
        tampered["proposal_sha256"] = "0" * 64
        self.assertFalse(mod.verify_proposal(tampered)["valid"])

        slug_prop = mod.propose_evolution({"span_count": 1, "total_tokens": 100, "error_hotspots": [{"tool": "../etc/passwd", "count": 2}, {"tool": "foo..bar", "count": 2}], "latency_hotspots": [], "policy_denials": []})
        self.assertNotIn("..", slug_prop["proposals"][0]["target"])
        self.assertNotIn("..", slug_prop["proposals"][1]["target"])

    def test_07_multi_harness_rig_hardening_and_visual_anti_slop_gate(self) -> None:
        res = subprocess.run(
            [sys.executable, str(ROOT / "core" / "scripts" / "rig-runner.py"), "--self-test"],
            cwd=str(ROOT),
            capture_output=True,
            text=True,
            check=False,
        )
        self.assertEqual(res.returncode, 0, res.stderr + res.stdout)
        self.assertTrue((ROOT / "core" / "policies" / "rig.example.yaml").is_file())
        self.assertTrue((ROOT / "docs" / "multi-harness-rig.md").is_file())

        spec = importlib.util.spec_from_file_location(
            "rig_runner_v63", str(ROOT / "core" / "scripts" / "rig-runner.py")
        )
        mod = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(mod)

        # Fallback YAML parser must match PyYAML on rig.example.yaml
        raw_text = (ROOT / "core" / "policies" / "rig.example.yaml").read_text(encoding="utf-8")
        fallback_cfg = mod._parse_yaml_fallback(raw_text)
        self.assertEqual(len(fallback_cfg["workers"]), 4)
        self.assertEqual(mod.validate_rig_config(fallback_cfg), [])

        bad_cfg = {
            "rig_name": "bad-rig",
            "budget": {"max_total_usd": float("nan")},
            "workers": [{"id": "w1", "harness": "claude", "role": "nonexistent-role", "scope": "../etc", "max_usd": 1.0}],
        }
        errs = mod.validate_rig_config(bad_cfg)
        self.assertGreaterEqual(len(errs), 3)

        with tempfile.TemporaryDirectory() as tmp:
            db = Path(tmp) / "rig.db"
            mod.plan_run(fallback_cfg, db, run_id="dup-1")
            with self.assertRaises(ValueError):
                mod.plan_run(fallback_cfg, db, run_id="dup-1")
            with self.assertRaises(ValueError):
                mod.record_decision(db, "nonexistent-run", "approved", "ghost")
            with self.assertRaises(ValueError):
                mod.record_decision(db, "dup-1", "maybe", "invalid verdict")

        quoted_cfg = mod._parse_yaml_fallback('rig_name: "release #42"\nbudget:\n  max_total_usd: 10\nworkers:\n  - id: w1\n    harness: claude\n    role: reviewer\n    max_usd: 5\n')
        self.assertEqual(quoted_cfg["rig_name"], "release #42")
        self.assertEqual(
            mod._strip_yaml_comment('rig_name: "release \\"alpha\\" #42" # trailing'),
            'rig_name: "release \\"alpha\\" #42"',
        )

        skill_md = ROOT / "core" / "skills" / "frontend" / "anti-ui-slop-finish-gate" / "SKILL.md"
        lines = skill_md.read_text(encoding="utf-8").splitlines()
        self.assertLess(len(lines), 200)
        joined = "\n".join(lines)
        for verb in ("polish", "bolder", "critique", "audit"):
            self.assertIn(verb, joined)

        wf = (ROOT / "core" / "workflows" / "browser-testing-with-devtools.md").read_text(encoding="utf-8")
        self.assertIn("critique pass", wf)

    def test_08_antigravity_skills_alignment_and_budget_compliance(self) -> None:
        skill_files = sorted(
            list((ROOT / "core" / "skills").glob("*/*/SKILL.md"))
            + list(ROOT.glob("overlays/*/skills/*/SKILL.md"))
        )
        self.assertEqual(len(skill_files), 199)

        neg_trigger_count = 0
        est_entry_chars = 0
        for sf in skill_files:
            raw = sf.read_text(encoding="utf-8")
            self.assertLess(len(raw.splitlines()), 200, f"{sf} >= 200 lines")
            self.assertLess(len(raw.encode("utf-8")), 20_000, f"{sf} >= 20000 bytes")
            fm_text = raw.split("---", 2)[1]
            meta = yaml.safe_load(fm_text)
            desc = meta.get("description", "")
            self.assertLessEqual(len(desc), 160, f"{sf.parent.name} desc > 160: {len(desc)}")
            self.assertIn("Use when ", desc, f"{sf.parent.name} missing 'Use when '")
            if re.search(r"(; not |—not |Don't use|not for )", desc, re.I):
                neg_trigger_count += 1
            est_entry_chars += (2 * len(sf.parent.name)) + 74 + len(desc)
            refs_dir = sf.parent / "references"
            if refs_dir.is_dir():
                for rf in refs_dir.rglob("*"):
                    if rf.is_file():
                        self.assertEqual(len(rf.relative_to(refs_dir).parts), 1, f"Nested ref: {rf}")

        self.assertGreaterEqual(neg_trigger_count, 25)
        self.assertLess(est_entry_chars // 4, 16_000)

        # Negative tests for validate-skills.py guards
        scripts_dir = str(ROOT / "core" / "scripts")
        if scripts_dir not in sys.path:
            sys.path.insert(0, scripts_dir)
        v_spec = importlib.util.spec_from_file_location("validate_skills_v63", ROOT / "core" / "scripts" / "validate-skills.py")
        v_mod = importlib.util.module_from_spec(v_spec)
        v_spec.loader.exec_module(v_mod)
        self.assertEqual(v_mod.validate_customization_budget(skill_files), [])
        with tempfile.TemporaryDirectory() as tmp:
            bad_skill = Path(tmp) / "bad-budget-skill"
            (bad_skill / "references" / "nested").mkdir(parents=True)
            (bad_skill / "references" / "nested" / "deep.md").write_text("# Deep\n", encoding="utf-8")
            long_desc = "Use when testing budget overflow " + ("a" * 140)
            bad_md = bad_skill / "SKILL.md"
            bad_md.write_text(
                "\n".join([
                    "---",
                    "name: bad-budget-skill",
                    f"description: {long_desc}",
                    'version: "1.0.0"',
                    "allowed-tools: [read_file]",
                    "---",
                    "",
                    "# Bad Budget Skill",
                    "",
                    "## Core Rules",
                    "- rule",
                    "## Suggested Process",
                    "1. step",
                    "## Checklist",
                    "- [ ] 1",
                    "- [ ] 2",
                    "- [ ] 3",
                    "- [ ] 4",
                    "- [ ] 5",
                    "## Red Flags",
                    "- flag",
                    "## Common Rationalizations",
                    "| R | A |",
                    "|---|---|",
                    "| x | y |",
                    "## Failure Modes",
                    "- mode",
                    "## Security Guardrails",
                    "- guard",
                    "## Related Skills",
                    "- **write-tests**: unit tests",
                ]),
                encoding="utf-8",
            )
            errs = v_mod.validate_skill(bad_md, {"bad-budget-skill", "write-tests"})
            joined_errs = "\n".join(errs)
            self.assertIn("160 characters", joined_errs)
            self.assertIn("one level deep", joined_errs)
            bloated_files = [bad_md] * 300
            budget_errs = v_mod.validate_customization_budget(bloated_files)
            self.assertEqual(len(budget_errs), 1)
            self.assertIn("exceeds", budget_errs[0])

        agy_md = (ROOT / "adapters" / "antigravity" / "ANTIGRAVITY.md").read_text(encoding="utf-8")
        self.assertIn("29 Workflows", agy_md)
        self.assertEqual(agy_md.splitlines()[29], "2. **Two-Tier JIT Skill Discovery**:")
        for needle in ("20,000", "24,000", "46,080", ".agents/skills", "Remote Agents"):
            self.assertIn(needle, agy_md)

        # Verify relative link in incremental-implementation works in both repo layout and flattened plugin layout
        inc_md = (ROOT / "core" / "skills" / "foundation" / "incremental-implementation" / "SKILL.md").read_text(encoding="utf-8")
        rel_ref = "../refactor-legacy-code/references/strangler-fig-seams-and-characterization-tests.md"
        self.assertIn(rel_ref, inc_md)
        self.assertTrue((ROOT / "core" / "skills" / "foundation" / "incremental-implementation" / rel_ref).resolve().is_file())

        sync_script = ROOT / "core" / "scripts" / "sync-antigravity-plugin.py"
        sync_res = sync_plugin_self_test_clean()
        self.assertEqual(sync_res.returncode, 0, sync_res.stderr + sync_res.stdout)

        # CLI validation & non-destructive export tests
        with tempfile.TemporaryDirectory() as tmp:
            for bad_args in (["--pack", "../etc"], ["--preset", "unknown-xyz"], ["--export-workspace-agents", tmp, "--check"]):
                bad_res = subprocess.run(
                    [sys.executable, str(sync_script), *bad_args],
                    cwd=str(ROOT),
                    capture_output=True,
                    text=True,
                    check=False,
                )
                self.assertEqual(bad_res.returncode, 2, f"{bad_args} -> {bad_res.returncode}: {bad_res.stderr}")
                self.assertNotIn("Traceback", bad_res.stderr)

            custom_dir = Path(tmp) / ".agents" / "skills" / "custom-local"
            custom_dir.mkdir(parents=True)
            (custom_dir / "SKILL.md").write_text("---\nname: custom-local\n---\n", encoding="utf-8")
            exp_res = subprocess.run(
                [sys.executable, str(sync_script), "--export-workspace-agents", tmp, "--preset", "core-10"],
                cwd=str(ROOT),
                capture_output=True,
                text=True,
                check=False,
            )
            self.assertEqual(exp_res.returncode, 0, exp_res.stderr + exp_res.stdout)
            self.assertTrue((custom_dir / "SKILL.md").is_file())
            self.assertTrue((Path(tmp) / ".agents" / "skills" / "review-code" / "SKILL.md").is_file())

        ready_script = ROOT / "core" / "skills" / "agent" / "author-agent-skills" / "scripts" / "audit_skill_readiness.py"
        ready_res = subprocess.run(
            [sys.executable, str(ready_script), "--self-test"],
            cwd=str(ROOT),
            capture_output=True,
            text=True,
            check=False,
        )
        self.assertEqual(ready_res.returncode, 0, ready_res.stderr + ready_res.stdout)


if __name__ == "__main__":
    unittest.main()
