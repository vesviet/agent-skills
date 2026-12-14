"""Deterministify CLI, AST safety, playbook, and repository structural pins."""

from __future__ import annotations

import ast
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

_TESTS_DIR = Path(__file__).resolve().parent.parent
if str(_TESTS_DIR) not in sys.path:
    sys.path.insert(0, str(_TESTS_DIR))

from _support import load_module as _load_module

REPO_ROOT = Path(__file__).resolve().parents[2]
PRESETS_PATH = REPO_ROOT / "core" / "policies" / "harness-presets.json"
PROFILE_SCOPE_SCRIPT = REPO_ROOT / "core" / "scripts" / "profile-scope.py"
MEMORY_VAULT_SCRIPT = REPO_ROOT / "core" / "scripts" / "manage-memory-vault.py"
DETERMINISTIFY_SCRIPT = REPO_ROOT / "core" / "scripts" / "deterministify.py"
DETERMINISTIFY_DOC = REPO_ROOT / "docs" / "deterministify.md"


def _run(cmd: list[str], cwd: Path | None = None, env: dict[str, str] | None = None) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        cmd,
        cwd=str(cwd) if cwd else None,
        env=env,
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        check=False,
    )


class TestDeterministifyAndRepoPins(unittest.TestCase):
    """F10: Deterministify CLI, AST safety, playbook, and repo structural pins."""

    def test_cli_self_test_passes(self) -> None:
        res = _run([sys.executable, str(DETERMINISTIFY_SCRIPT), "--self-test"])
        self.assertEqual(res.returncode, 0, res.stdout + res.stderr)

    def test_scan_generate_verify_end_to_end(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            tmp_path = Path(tmp)
            repo = tmp_path / "repo"
            (repo / "src").mkdir(parents=True)
            (repo / "docs").mkdir(parents=True)
            (repo / "VERSION").write_text("5.11.1\n", encoding="utf-8")
            (repo / "package.json").write_text(json.dumps({"version": "5.11.1"}), encoding="utf-8")
            (repo / "src" / "main.py").write_text("def ok():\n    return 1\n", encoding="utf-8")
            (repo / "docs" / "readme.md").write_text("## Verification\nRun pytest.\n", encoding="utf-8")

            rules_md = repo / "rules.md"
            rules_md.write_text(
                "\n".join(
                    [
                        "- NEVER use `mock_impl` in `src/*.py`",
                        "- NEVER use `mock_impl` in `src/*.py`",
                        "- `docs/*.md` MUST be <= 10 lines",
                        "- `package.json` key `version` MUST match `VERSION`",
                        "- `docs/*.md` MUST have heading `## Verification`",
                        "- ALWAYS write maintainable code.",
                    ]
                ),
                encoding="utf-8",
            )

            manifest_path = tmp_path / "manifest.json"
            test_path = tmp_path / "test_gen.py"
            script_path = tmp_path / "check_gen.py"

            scan_res = _run(
                [sys.executable, str(DETERMINISTIFY_SCRIPT), "scan", "--input", str(rules_md), "--out", str(manifest_path), "--json"]
            )
            self.assertEqual(scan_res.returncode, 0, scan_res.stderr)
            manifest = json.loads(scan_res.stdout)
            self.assertEqual(manifest["rule_count"], 5)
            self.assertEqual(manifest["counts_by_kind"]["advisory_manual"], 1)

            gen_res = _run(
                [
                    sys.executable,
                    str(DETERMINISTIFY_SCRIPT),
                    "generate",
                    "--manifest",
                    str(manifest_path),
                    "--out-test",
                    str(test_path),
                    "--out-script",
                    str(script_path),
                    "--json",
                ]
            )
            self.assertEqual(gen_res.returncode, 0, gen_res.stderr)

            for py_file in (test_path, script_path):
                code = py_file.read_text(encoding="utf-8")
                tree = ast.parse(code)
                for node in ast.walk(tree):
                    if isinstance(node, ast.Call) and isinstance(node.func, ast.Name):
                        self.assertNotIn(node.func.id, {"eval", "exec", "compile"})

            # Run generated script and test against compliant repo
            self.assertEqual(_run([sys.executable, str(script_path), "--self-test"]).returncode, 0)
            self.assertEqual(_run([sys.executable, str(script_path), "--repo-root", str(repo)]).returncode, 0)
            env = dict(os.environ)
            env["DETERMINISTIFY_REPO_ROOT"] = str(repo)
            self.assertEqual(_run([sys.executable, str(test_path)], env=env).returncode, 0)

            # Mutate repo to violate regex_ban -> both verify and generated script fail
            (repo / "src" / "main.py").write_text("x = mock_impl()\n", encoding="utf-8")
            self.assertEqual(
                _run([sys.executable, str(DETERMINISTIFY_SCRIPT), "verify", "--manifest", str(manifest_path), "--repo-root", str(repo)]).returncode,
                1,
            )
            self.assertEqual(_run([sys.executable, str(script_path), "--repo-root", str(repo)]).returncode, 1)

            # Restore and verify --strict fails on advisory_manual
            (repo / "src" / "main.py").write_text("def ok():\n    return 1\n", encoding="utf-8")
            self.assertEqual(
                _run([sys.executable, str(DETERMINISTIFY_SCRIPT), "verify", "--manifest", str(manifest_path), "--repo-root", str(repo), "--strict"]).returncode,
                1,
            )

    def test_backtick_bold_yaml_comments_missing_ref_and_invalid_regex(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            tmp_path = Path(tmp)
            repo = tmp_path / "repo"
            (repo / "docs").mkdir(parents=True)
            (repo / "src").mkdir(parents=True)
            (repo / "VERSION").write_text("1.0.0\n", encoding="utf-8")
            (repo / "cfg.yaml").write_text('version: "1.0.0" # inline comment\n', encoding="utf-8")
            (repo / "docs" / "a.md").write_text("> **Answer-first:** Compliant.\n", encoding="utf-8")
            (repo / "src" / "a.py").write_text("x = 1\n", encoding="utf-8")

            rules_md = repo / "rules.md"
            rules_md.write_text(
                "\n".join(
                    [
                        "- `docs/*.md` **MUST** contain callout `> **Answer-first:**`",
                        '- `cfg.yaml` key `version` MUST equal `"1.0.0"`',
                        "- `cfg.yaml` key `version` MUST match `VERSION`",
                    ]
                ),
                encoding="utf-8",
            )
            manifest_path = tmp_path / "manifest.json"
            script_path = tmp_path / "check_gen.py"
            test_path = tmp_path / "test_gen.py"

            scan_res = _run(
                [sys.executable, str(DETERMINISTIFY_SCRIPT), "scan", "--input", str(rules_md), "--out", str(manifest_path), "--json"]
            )
            self.assertEqual(scan_res.returncode, 0, scan_res.stderr)
            manifest = json.loads(scan_res.stdout)
            callout_rules = [r for r in manifest["rules"] if r["kind"] == "markdown_invariant"]
            self.assertEqual(callout_rules[0]["spec"]["value"], "> **Answer-first:**")

            gen_res = _run(
                [
                    sys.executable,
                    str(DETERMINISTIFY_SCRIPT),
                    "generate",
                    "--manifest",
                    str(manifest_path),
                    "--out-test",
                    str(test_path),
                    "--out-script",
                    str(script_path),
                ]
            )
            self.assertEqual(gen_res.returncode, 0, gen_res.stderr)

            # Both verify and generated script/test must pass on compliant repo with YAML inline comment and **Answer-first:**
            ver_ok = _run([sys.executable, str(DETERMINISTIFY_SCRIPT), "verify", "--manifest", str(manifest_path), "--repo-root", str(repo), "--json"])
            self.assertEqual(ver_ok.returncode, 0, ver_ok.stdout)
            scr_ok = _run([sys.executable, str(script_path), "--repo-root", str(repo), "--json"])
            self.assertEqual(scr_ok.returncode, 0, scr_ok.stdout)
            env = dict(os.environ)
            env["DETERMINISTIFY_REPO_ROOT"] = str(repo)
            tst_ok = _run([sys.executable, str(test_path)], env=env)
            self.assertEqual(tst_ok.returncode, 0, tst_ok.stdout + tst_ok.stderr)

            # Missing ref_file must report structured JSON failure in both verify and generated script (no traceback)
            (repo / "VERSION").unlink()
            ver_miss = _run([sys.executable, str(DETERMINISTIFY_SCRIPT), "verify", "--manifest", str(manifest_path), "--repo-root", str(repo), "--json"])
            self.assertEqual(ver_miss.returncode, 1)
            self.assertFalse(json.loads(ver_miss.stdout)["ok"])
            scr_miss = _run([sys.executable, str(script_path), "--repo-root", str(repo), "--json"])
            self.assertEqual(scr_miss.returncode, 1)
            self.assertNotIn("Traceback", scr_miss.stderr)
            self.assertFalse(json.loads(scr_miss.stdout)["ok"])

            # Invalid regex in markdown must fail cleanly at scan time
            bad_rx_md = tmp_path / "bad_rx.md"
            bad_rx_md.write_text("- NEVER use regex `[unclosed` in `src/*.py`\n", encoding="utf-8")
            bad_scan = _run([sys.executable, str(DETERMINISTIFY_SCRIPT), "scan", "--input", str(bad_rx_md)])
            self.assertEqual(bad_scan.returncode, 1)
            self.assertIn("ERROR:", bad_scan.stderr)
            self.assertNotIn("Traceback", bad_scan.stderr)

            # Hand-authored manifest with invalid regex must fail cleanly without traceback in verify & generated script
            hand_manifest = tmp_path / "hand.json"
            hand_manifest.write_text(
                json.dumps(
                    {
                        "schema_version": "1.0",
                        "rules": [
                            {
                                "rule_id": "regex_ban-bad00001",
                                "kind": "regex_ban",
                                "severity": "error",
                                "statement": "Bad regex",
                                "spec": {"globs": ["src/*.py"], "pattern": "[unclosed", "mode": "forbid", "flags": ""},
                                "sources": ["hand.json:1"],
                            }
                        ],
                    }
                ),
                encoding="utf-8",
            )
            ver_bad_rx = _run([sys.executable, str(DETERMINISTIFY_SCRIPT), "verify", "--manifest", str(hand_manifest), "--repo-root", str(repo), "--json"])
            self.assertEqual(ver_bad_rx.returncode, 1)
            self.assertNotIn("Traceback", ver_bad_rx.stderr)
            self.assertFalse(json.loads(ver_bad_rx.stdout)["ok"])

            bad_script = tmp_path / "bad_script.py"
            self.assertEqual(
                _run([sys.executable, str(DETERMINISTIFY_SCRIPT), "generate", "--manifest", str(hand_manifest), "--out-script", str(bad_script)]).returncode,
                0,
            )
            scr_bad_rx = _run([sys.executable, str(bad_script), "--repo-root", str(repo), "--json"])
            self.assertEqual(scr_bad_rx.returncode, 1)
            self.assertNotIn("Traceback", scr_bad_rx.stderr)
            self.assertFalse(json.loads(scr_bad_rx.stdout)["ok"])

    def test_playbook_and_repository_pins_preserved(self) -> None:
        self.assertTrue(DETERMINISTIFY_DOC.is_file())
        doc_text = DETERMINISTIFY_DOC.read_text(encoding="utf-8")
        self.assertIn("Deterministify", doc_text)
        self.assertNotIn("thought process", doc_text)
        self.assertNotIn("P0/P1/P2", doc_text)
        expected_version = (REPO_ROOT / "VERSION").read_text(encoding="utf-8").strip()
        for match in re.findall(r"agent-skills[ @v]+([0-9]+\.[0-9]+\.[0-9]+)", doc_text):
            self.assertEqual(match, expected_version)

        workflows = [p for p in (REPO_ROOT / "core" / "workflows").glob("*.md") if p.name != "README.md"]
        self.assertEqual(len(workflows), 29)

        schemas = list((REPO_ROOT / "core" / "contracts" / "schemas").glob("*.json"))
        self.assertEqual(len(schemas), 63)

        core_skills = list((REPO_ROOT / "core" / "skills").glob("*/*/SKILL.md"))
        overlay_skills = list((REPO_ROOT / "overlays").glob("*/skills/*/SKILL.md"))
        self.assertEqual(len(core_skills), 185)
        self.assertEqual(len(core_skills) + len(overlay_skills), 199)

        val_all = (REPO_ROOT / "core" / "scripts" / "validate-all.py").read_text(encoding="utf-8")
        self.assertNotIn("deterministify.py", val_all)
        self.assertNotIn("profile-scope.py", val_all)

        re_role = (REPO_ROOT / "core" / "roles" / "reverse-engineer.md").read_text(encoding="utf-8")
        self.assertIn("reverse-engineer-binary", re_role)

    def test_dotfile_globs_preserved_and_path_traversal_null_count_fail_closed(self) -> None:
        mod = _load_module("det_adv_mod", DETERMINISTIFY_SCRIPT)
        with tempfile.TemporaryDirectory() as tmp:
            base = Path(tmp)
            outside = base / "outside"
            outside.mkdir()
            (outside / "secret.txt").write_text("topsecret\n", encoding="utf-8")

            repo = base / "repo"
            (repo / ".cursor").mkdir(parents=True)
            (repo / ".cursor" / "hooks.json").write_text('{"version": 1}\n', encoding="utf-8")
            (repo / ".env.example").write_text("KEY=1\n", encoding="utf-8")
            (repo / "cfg.json").write_text('{"secret": "topsecret"}\n', encoding="utf-8")
            (repo / "a.py").write_text("x = 1\n", encoding="utf-8")

            self.assertEqual([p.name for p in mod._glob_files(repo, [".cursor/hooks.json"])], ["hooks.json"])
            self.assertEqual([p.name for p in mod._glob_files(repo, ["./.cursor/hooks.json"])], ["hooks.json"])
            self.assertEqual([p.name for p in mod._glob_files(repo, [".env*"])], [".env.example"])

            dot_rule = {
                "rule_id": "sf-dot",
                "kind": "structured_field",
                "severity": "error",
                "statement": "Dotfile check",
                "spec": {"glob": ".cursor/hooks.json", "format": "json", "key_path": "version", "op": "equals", "value": 1, "ref_file": None},
                "sources": ["adv:1"],
            }
            self.assertEqual(mod.evaluate_rule(dot_rule, repo)["status"], "pass")

            bad_rules = [
                {"rule_id": "fi-trav-ex", "kind": "file_invariant", "severity": "error", "statement": "trav", "spec": {"path": "../outside/secret.txt", "glob": None, "check": "exists", "value": None}, "sources": ["adv:2"]},
                {"rule_id": "fi-trav-no", "kind": "file_invariant", "severity": "error", "statement": "trav", "spec": {"path": "../outside/secret.txt", "glob": None, "check": "not_exists", "value": None}, "sources": ["adv:3"]},
                {"rule_id": "sf-trav", "kind": "structured_field", "severity": "error", "statement": "trav", "spec": {"glob": "cfg.json", "format": "json", "key_path": "secret", "op": "matches_file", "value": None, "ref_file": "../outside/secret.txt"}, "sources": ["adv:4"]},
                {"rule_id": "fi-null", "kind": "file_invariant", "severity": "error", "statement": "null", "spec": {"path": None, "glob": "*.py", "check": "exact_count", "value": None}, "sources": ["adv:5"]},
                {"rule_id": "fi-bool", "kind": "file_invariant", "severity": "error", "statement": "bool", "spec": {"path": None, "glob": "*.py", "check": "max_lines", "value": True}, "sources": ["adv:6"]},
                {"rule_id": "rx-abs", "kind": "regex_ban", "severity": "error", "statement": "abs", "spec": {"globs": ["/etc/*.conf"], "pattern": "root", "mode": "forbid", "flags": ""}, "sources": ["adv:7"]},
            ]
            for rule in bad_rules:
                res = mod.evaluate_rule(rule, repo)
                self.assertEqual(res["status"], "fail", res)

            # Verify generated standalone validator script mirrors dotfile & traversal behavior
            gen_script = base / "gen_val.py"
            gen_script.write_text(mod.render_validator_script({"rules": [dot_rule]}), encoding="utf-8")
            self.assertEqual(_run([sys.executable, str(gen_script), "--repo-root", str(repo)]).returncode, 0)

            gen_bad_script = base / "gen_bad.py"
            gen_bad_script.write_text(mod.render_validator_script({"rules": bad_rules}), encoding="utf-8")
            bad_out = _run([sys.executable, str(gen_bad_script), "--repo-root", str(repo), "--json"])
            self.assertEqual(bad_out.returncode, 1)
            self.assertNotIn("Traceback", bad_out.stderr)
            self.assertEqual(len(json.loads(bad_out.stdout)["findings"]), len(bad_rules))

    def test_file_invariant_unknown_check_and_empty_not_exists_fail_closed(self) -> None:
        mod = _load_module("det_r4_mod", DETERMINISTIFY_SCRIPT)
        with tempfile.TemporaryDirectory() as tmp:
            repo = Path(tmp) / "repo"
            repo.mkdir()
            (repo / "a.py").write_text("x = 1\n", encoding="utf-8")

            invalid_rules = [
                {
                    "rule_id": "fi-unk",
                    "kind": "file_invariant",
                    "severity": "error",
                    "statement": "Unknown check",
                    "spec": {"path": "a.py", "glob": None, "check": "nonexistent_check", "value": None},
                    "sources": ["adv:1"],
                },
                {
                    "rule_id": "fi-empty-ne",
                    "kind": "file_invariant",
                    "severity": "error",
                    "statement": "Empty not_exists",
                    "spec": {"path": None, "glob": None, "check": "not_exists", "value": None},
                    "sources": ["adv:2"],
                },
            ]
            for rule in invalid_rules:
                res = mod.evaluate_rule(rule, repo)
                self.assertEqual(res["status"], "fail", res)
                self.assertTrue(res["violations"], res)

            gen_script = Path(tmp) / "gen_invalid_fi.py"
            gen_script.write_text(mod.render_validator_script({"rules": invalid_rules}), encoding="utf-8")
            out = _run([sys.executable, str(gen_script), "--repo-root", str(repo), "--json"])
            self.assertEqual(out.returncode, 1, out.stdout + out.stderr)
            payload = json.loads(out.stdout)
            self.assertFalse(payload["ok"])
            self.assertEqual(len(payload["findings"]), len(invalid_rules))

    def test_generated_test_handles_empty_env_and_nested_test_paths(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            base = Path(tmp)
            project = base / "project"
            other_cwd = base / "other_cwd"
            other_cwd.mkdir(parents=True)
            (project / "src").mkdir(parents=True)
            (project / "VERSION").write_text("5.11.1\n", encoding="utf-8")
            (project / "src" / "ok.py").write_text("def clean() -> int:\n    return 1\n", encoding="utf-8")

            rules_md = project / "rules.md"
            rules_md.write_text("# Rules\n\n- NEVER use `mock_impl` in `src/*.py`\n", encoding="utf-8")

            test_1level = project / "tests" / "test_1level.py"
            test_nested = project / "tests" / "nested" / "test_nested.py"

            for out_test in (test_1level, test_nested):
                gen = _run(
                    [
                        sys.executable,
                        str(DETERMINISTIFY_SCRIPT),
                        "generate",
                        "--input",
                        str(rules_md),
                        "--out-test",
                        str(out_test),
                    ]
                )
                self.assertEqual(gen.returncode, 0, gen.stdout + gen.stderr)

            # (a) Empty DETERMINISTIFY_REPO_ROOT="" from another cwd resolves repo root cleanly
            env_empty = dict(os.environ)
            env_empty["DETERMINISTIFY_REPO_ROOT"] = ""
            res_empty = _run([sys.executable, str(test_1level)], cwd=other_cwd, env=env_empty)
            self.assertEqual(res_empty.returncode, 0, res_empty.stdout + res_empty.stderr)

            # (b) 2-level nested test without DETERMINISTIFY_REPO_ROOT passes when clean, fails when violated
            env_unset = dict(os.environ)
            env_unset.pop("DETERMINISTIFY_REPO_ROOT", None)
            res_nested_ok = _run([sys.executable, str(test_nested)], cwd=other_cwd, env=env_unset)
            self.assertEqual(res_nested_ok.returncode, 0, res_nested_ok.stdout + res_nested_ok.stderr)

            (project / "src" / "bad.py").write_text("x = mock_impl()\n", encoding="utf-8")
            res_nested_fail = _run([sys.executable, str(test_nested)], cwd=other_cwd, env=env_unset)
            self.assertNotEqual(res_nested_fail.returncode, 0, res_nested_fail.stdout + res_nested_fail.stderr)

    def test_unknown_structured_op_markdown_check_fail_closed_and_yaml_bom(self) -> None:
        mod = _load_module("det_r5_mod", DETERMINISTIFY_SCRIPT)
        with tempfile.TemporaryDirectory() as tmp:
            repo = Path(tmp) / "repo"
            repo.mkdir()
            (repo / "data.json").write_text('{"x": 1}\n', encoding="utf-8")
            (repo / "doc.md").write_text("# Title\n\n> **Note:** ok\n", encoding="utf-8")
            (repo / "bom.yaml").write_text("\ufeffname: hello\n", encoding="utf-8")

            self.assertEqual(mod.parse_yaml_stdlib("\ufeffname: hello\n"), {"name": "hello"})

            bom_rule = {
                "rule_id": "sf-bom",
                "kind": "structured_field",
                "severity": "error",
                "statement": "BOM YAML key equals",
                "spec": {"glob": "bom.yaml", "format": "yaml", "key_path": "name", "op": "equals", "value": "hello", "ref_file": None},
                "sources": ["adv:1"],
            }
            valid_rules = [
                bom_rule,
                {
                    "rule_id": "sf-exists",
                    "kind": "structured_field",
                    "severity": "error",
                    "statement": "Key exists",
                    "spec": {"glob": "data.json", "format": "json", "key_path": "x", "op": "exists", "value": None, "ref_file": None},
                    "sources": ["adv:2"],
                },
                {
                    "rule_id": "sf-in",
                    "kind": "structured_field",
                    "severity": "error",
                    "statement": "Key in list",
                    "spec": {"glob": "data.json", "format": "json", "key_path": "x", "op": "in", "value": [1, 2], "ref_file": None},
                    "sources": ["adv:3"],
                },
                {
                    "rule_id": "md-head",
                    "kind": "markdown_invariant",
                    "severity": "error",
                    "statement": "Required heading",
                    "spec": {"glob": "doc.md", "check": "required_heading", "value": "# Title", "exclude_names": []},
                    "sources": ["adv:4"],
                },
                {
                    "rule_id": "md-callout",
                    "kind": "markdown_invariant",
                    "severity": "error",
                    "statement": "Required callout",
                    "spec": {"glob": "doc.md", "check": "required_callout", "value": "> **Note:**", "exclude_names": []},
                    "sources": ["adv:5"],
                },
                {
                    "rule_id": "md-forbid",
                    "kind": "markdown_invariant",
                    "severity": "error",
                    "statement": "Forbidden text",
                    "spec": {"glob": "doc.md", "check": "forbidden_text", "value": "SECRET_LEAK", "exclude_names": []},
                    "sources": ["adv:6"],
                },
            ]
            for rule in valid_rules:
                res = mod.evaluate_rule(rule, repo)
                self.assertEqual(res["status"], "pass", res)

            invalid_rules = [
                {
                    "rule_id": "sf-unk",
                    "kind": "structured_field",
                    "severity": "error",
                    "statement": "Unknown structured op",
                    "spec": {"glob": "data.json", "format": "json", "key_path": "x", "op": "bogus_op", "value": 999, "ref_file": None},
                    "sources": ["adv:7"],
                },
                {
                    "rule_id": "md-unk",
                    "kind": "markdown_invariant",
                    "severity": "error",
                    "statement": "Unknown markdown check",
                    "spec": {"glob": "doc.md", "check": "bogus_check", "value": "must_exist", "exclude_names": []},
                    "sources": ["adv:8"],
                },
            ]
            for rule in invalid_rules:
                res = mod.evaluate_rule(rule, repo)
                self.assertEqual(res["status"], "fail", res)
                self.assertTrue(res["violations"], res)

            gen_ok = Path(tmp) / "gen_ok_r5.py"
            gen_ok.write_text(mod.render_validator_script({"rules": valid_rules}), encoding="utf-8")
            out_ok = _run([sys.executable, str(gen_ok), "--repo-root", str(repo), "--json"])
            self.assertEqual(out_ok.returncode, 0, out_ok.stdout + out_ok.stderr)
            self.assertTrue(json.loads(out_ok.stdout)["ok"])

            gen_bad = Path(tmp) / "gen_bad_r5.py"
            gen_bad.write_text(mod.render_validator_script({"rules": invalid_rules}), encoding="utf-8")
            out_bad = _run([sys.executable, str(gen_bad), "--repo-root", str(repo), "--json"])
            self.assertEqual(out_bad.returncode, 1, out_bad.stdout + out_bad.stderr)
            payload_bad = json.loads(out_bad.stdout)
            self.assertFalse(payload_bad["ok"])
            self.assertEqual(len(payload_bad["findings"]), len(invalid_rules))

    def test_unknown_rule_kind_and_nonlist_in_op_fail_closed(self) -> None:
        mod = _load_module("det_r6_mod", DETERMINISTIFY_SCRIPT)
        with tempfile.TemporaryDirectory() as tmp:
            tmp_path = Path(tmp)
            repo = tmp_path / "repo"
            repo.mkdir()
            (repo / "data.json").write_text('{"s": "a", "n": 1}\n', encoding="utf-8")

            unk_rule = {
                "rule_id": "unk-1",
                "kind": "typo_kind",
                "severity": "error",
                "statement": "Unknown rule kind",
                "spec": {},
                "sources": ["adv:1"],
            }
            res_unk = mod.evaluate_rule(unk_rule, repo)
            self.assertEqual(res_unk["status"], "fail", res_unk)
            self.assertTrue(any("Unknown rule kind" in v for v in res_unk["violations"]), res_unk)

            unk_manifest = tmp_path / "unk_manifest.json"
            unk_manifest.write_text(
                json.dumps({"schema_version": "1.0", "rules": [unk_rule]}),
                encoding="utf-8",
            )
            cli_unk = _run(
                [sys.executable, str(DETERMINISTIFY_SCRIPT), "verify", "--manifest", str(unk_manifest), "--repo-root", str(repo), "--json"]
            )
            self.assertEqual(cli_unk.returncode, 1, cli_unk.stdout + cli_unk.stderr)
            cli_payload = json.loads(cli_unk.stdout)
            self.assertFalse(cli_payload["ok"])
            self.assertEqual(cli_payload["results"][0]["status"], "fail")

            bad_in_rules = [
                {
                    "rule_id": "sf-in-int",
                    "kind": "structured_field",
                    "severity": "error",
                    "statement": "Non-list int for in op",
                    "spec": {"glob": "data.json", "format": "json", "key_path": "n", "op": "in", "value": 123, "ref_file": None},
                    "sources": ["adv:2"],
                },
                {
                    "rule_id": "sf-in-str",
                    "kind": "structured_field",
                    "severity": "error",
                    "statement": "Non-list str for in op",
                    "spec": {"glob": "data.json", "format": "json", "key_path": "s", "op": "in", "value": "abc", "ref_file": None},
                    "sources": ["adv:3"],
                },
                {
                    "rule_id": "sf-in-none",
                    "kind": "structured_field",
                    "severity": "error",
                    "statement": "Non-list None for in op",
                    "spec": {"glob": "data.json", "format": "json", "key_path": "s", "op": "in", "value": None, "ref_file": None},
                    "sources": ["adv:4"],
                },
                {
                    "rule_id": "sf-in-bool",
                    "kind": "structured_field",
                    "severity": "error",
                    "statement": "Non-list bool for in op",
                    "spec": {"glob": "data.json", "format": "json", "key_path": "s", "op": "in", "value": True, "ref_file": None},
                    "sources": ["adv:5"],
                },
            ]
            for rule in bad_in_rules:
                res_in = mod.evaluate_rule(rule, repo)
                self.assertEqual(res_in["status"], "fail", res_in)
                self.assertTrue(any("requires a list value" in v for v in res_in["violations"]), res_in)

            gen_in_script = tmp_path / "gen_bad_in.py"
            gen_in_script.write_text(mod.render_validator_script({"rules": bad_in_rules}), encoding="utf-8")
            out_in = _run([sys.executable, str(gen_in_script), "--repo-root", str(repo), "--json"])
            self.assertEqual(out_in.returncode, 1, out_in.stdout + out_in.stderr)
            self.assertNotIn("Traceback", out_in.stderr)
            payload_in = json.loads(out_in.stdout)
            self.assertFalse(payload_in["ok"])
            self.assertEqual(len(payload_in["findings"]), len(bad_in_rules))

            # Verify generated check_rule directly rejects unknown rule kind
            gen_mod = _load_module("gen_bad_in_mod", gen_in_script)
            unk_violations = gen_mod.check_rule(unk_rule, repo)
            self.assertTrue(any("Unknown rule kind" in v for v in unk_violations), unk_violations)

    def test_generate_without_rule_count_and_unknown_kind_fail_closed(self) -> None:
        mod = _load_module("det_r8_mod", DETERMINISTIFY_SCRIPT)
        with tempfile.TemporaryDirectory() as tmp:
            tmp_path = Path(tmp)
            repo = tmp_path / "repo"
            repo.mkdir()
            (repo / "x.txt").write_text("ok\n", encoding="utf-8")

            # 1. Valid manifest omitting rule_count must succeed under generate --json
            no_count_manifest = tmp_path / "no_count.json"
            no_count_manifest.write_text(
                json.dumps(
                    {
                        "schema_version": "1.0",
                        "rules": [
                            {
                                "rule_id": "fi-x",
                                "kind": "file_invariant",
                                "severity": "error",
                                "statement": "x.txt must exist",
                                "spec": {"path": "x.txt", "glob": None, "check": "exists", "value": None},
                                "sources": ["hand:1"],
                            }
                        ],
                    }
                ),
                encoding="utf-8",
            )
            out_script = tmp_path / "valid_gen.py"
            gen_ok = _run(
                [
                    sys.executable,
                    str(DETERMINISTIFY_SCRIPT),
                    "generate",
                    "--manifest",
                    str(no_count_manifest),
                    "--out-script",
                    str(out_script),
                    "--json",
                ]
            )
            self.assertEqual(gen_ok.returncode, 0, gen_ok.stdout + gen_ok.stderr)
            self.assertNotIn("Traceback", gen_ok.stderr)
            gen_payload = json.loads(gen_ok.stdout)
            self.assertTrue(gen_payload["ok"])
            self.assertEqual(gen_payload["rule_count"], 1)
            self.assertTrue(out_script.is_file())
            run_ok = _run([sys.executable, str(out_script), "--repo-root", str(repo), "--json"])
            self.assertEqual(run_ok.returncode, 0, run_ok.stdout + run_ok.stderr)
            self.assertTrue(json.loads(run_ok.stdout)["ok"])

            # 2. Unknown rule kind must fail closed in render_*, generate, scan, and verify --input
            unk_manifest = tmp_path / "unk_kind_manifest.json"
            unk_manifest_data = {
                "schema_version": "1.0",
                "rules": [
                    {
                        "rule_id": "unk-1",
                        "kind": "typo_kind",
                        "severity": "error",
                        "statement": "bad rule",
                        "spec": {},
                        "sources": ["hand:1"],
                    }
                ],
            }
            unk_manifest.write_text(json.dumps(unk_manifest_data), encoding="utf-8")

            with self.assertRaises(ValueError):
                mod.render_test_file(unk_manifest_data)
            with self.assertRaises(ValueError):
                mod.render_validator_script(unk_manifest_data)

            blocked_script = tmp_path / "blocked_gen.py"
            blocked_test = tmp_path / "blocked_test.py"
            gen_unk_scr = _run(
                [
                    sys.executable,
                    str(DETERMINISTIFY_SCRIPT),
                    "generate",
                    "--manifest",
                    str(unk_manifest),
                    "--out-script",
                    str(blocked_script),
                ]
            )
            self.assertEqual(gen_unk_scr.returncode, 1, gen_unk_scr.stdout + gen_unk_scr.stderr)
            self.assertIn("ERROR:", gen_unk_scr.stderr)
            self.assertNotIn("Traceback", gen_unk_scr.stderr)
            self.assertFalse(blocked_script.exists())

            gen_unk_tst = _run(
                [
                    sys.executable,
                    str(DETERMINISTIFY_SCRIPT),
                    "generate",
                    "--manifest",
                    str(unk_manifest),
                    "--out-test",
                    str(blocked_test),
                ]
            )
            self.assertEqual(gen_unk_tst.returncode, 1, gen_unk_tst.stdout + gen_unk_tst.stderr)
            self.assertIn("ERROR:", gen_unk_tst.stderr)
            self.assertFalse(blocked_test.exists())

            unk_rules_input = tmp_path / "unk_rules_input.json"
            unk_rules_input.write_text(
                json.dumps({"rules": [{"kind": "typo_kind", "statement": "bad", "spec": {}}]}),
                encoding="utf-8",
            )
            for cmd_args in (
                ["verify", "--input", str(unk_rules_input), "--repo-root", str(repo), "--json"],
                ["scan", "--input", str(unk_rules_input), "--json"],
                ["generate", "--input", str(unk_rules_input), "--out-script", str(blocked_script)],
            ):
                res = _run([sys.executable, str(DETERMINISTIFY_SCRIPT), *cmd_args])
                self.assertEqual(res.returncode, 1, f"{cmd_args}: {res.stdout}\n{res.stderr}")
                self.assertIn("ERROR:", res.stderr)
                self.assertNotIn("Traceback", res.stderr)
                self.assertFalse(blocked_script.exists())

    def test_r8_1_missing_or_nondict_spec_fails_closed(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            tmp_path = Path(tmp)
            repo = tmp_path / "repo"
            repo.mkdir()
            (repo / "VERSION").write_text("5.11.1\n", encoding="utf-8")

            bad_inputs = [
                ("missing_spec_list.json", json.dumps({"rules": [{"kind": "file_invariant", "statement": "missing spec"}]})),
                ("missing_spec_obj.json", json.dumps({"kind": "file_invariant", "statement": "missing spec"})),
                ("nondict_spec.json", json.dumps({"rules": [{"kind": "file_invariant", "statement": "bad", "spec": "VERSION"}]})),
                ("rules_not_list.json", json.dumps({"rules": "not-a-list"})),
                ("rules_item_not_dict.json", json.dumps({"rules": ["not-a-dict"]})),
                (
                    "bad_md_missing_spec.md",
                    "```yaml deterministify\nkind: file_invariant\nstatement: missing spec\n```\n",
                ),
                (
                    "bad_md_indent_spec.md",
                    "```yaml deterministify\nrules:\n  - kind: file_invariant\n    statement: indent bug\n    spec:\n    path: VERSION\n```\n",
                ),
            ]
            for fname, content in bad_inputs:
                fpath = tmp_path / fname
                fpath.write_text(content, encoding="utf-8")
                for cmd_args in (
                    ["scan", "--input", str(fpath), "--json"],
                    ["verify", "--input", str(fpath), "--repo-root", str(repo), "--json"],
                ):
                    res = _run([sys.executable, str(DETERMINISTIFY_SCRIPT), *cmd_args])
                    self.assertEqual(res.returncode, 1, f"{fname} {cmd_args}: {res.stdout}\n{res.stderr}")
                    self.assertIn("ERROR:", res.stderr)
                    self.assertNotIn("Traceback", res.stderr)

    def test_r8_2_missing_rule_id_nonlist_globs_and_forbidden_extensions(self) -> None:
        mod = _load_module("det_r9_mod", DETERMINISTIFY_SCRIPT)
        with tempfile.TemporaryDirectory() as tmp:
            tmp_path = Path(tmp)
            repo = tmp_path / "repo"
            (repo / "src").mkdir(parents=True)
            (repo / "src" / "app.py").write_text("x = 1\n", encoding="utf-8")

            # 1. Hand-authored manifest omitting rule_id must work in generate & verify without KeyError
            no_rid_manifest = tmp_path / "no_rid.json"
            no_rid_data = {
                "schema_version": "1.0",
                "rules": [
                    {
                        "kind": "file_invariant",
                        "statement": "x.txt must exist",
                        "spec": {"path": "x.txt", "check": "exists"},
                    }
                ],
            }
            no_rid_manifest.write_text(json.dumps(no_rid_data), encoding="utf-8")

            out_script = tmp_path / "gen_no_rid.py"
            out_test = tmp_path / "test_no_rid.py"
            res_gen = _run(
                [
                    sys.executable,
                    str(DETERMINISTIFY_SCRIPT),
                    "generate",
                    "--manifest",
                    str(no_rid_manifest),
                    "--out-script",
                    str(out_script),
                    "--out-test",
                    str(out_test),
                    "--json",
                ]
            )
            self.assertEqual(res_gen.returncode, 0, res_gen.stdout + res_gen.stderr)

            # Violating repo (missing x.txt) -> exits 1 with valid JSON findings, no KeyError
            res_viol = _run([sys.executable, str(out_script), "--repo-root", str(repo), "--json"])
            self.assertEqual(res_viol.returncode, 1, res_viol.stdout + res_viol.stderr)
            self.assertNotIn("Traceback", res_viol.stderr)
            viol_payload = json.loads(res_viol.stdout)
            self.assertFalse(viol_payload["ok"])
            self.assertTrue(viol_payload["findings"][0]["rule_id"].startswith("file_invariant-"))

            res_ver_viol = _run(
                [sys.executable, str(DETERMINISTIFY_SCRIPT), "verify", "--manifest", str(no_rid_manifest), "--repo-root", str(repo), "--json"]
            )
            self.assertEqual(res_ver_viol.returncode, 1, res_ver_viol.stdout + res_ver_viol.stderr)
            self.assertFalse(json.loads(res_ver_viol.stdout)["ok"])

            env = dict(os.environ)
            env["DETERMINISTIFY_REPO_ROOT"] = str(repo)
            self.assertNotEqual(_run([sys.executable, str(out_test)], env=env).returncode, 0)

            # Compliant repo (with x.txt) -> exits 0
            (repo / "x.txt").write_text("ok\n", encoding="utf-8")
            self.assertEqual(_run([sys.executable, str(out_script), "--repo-root", str(repo), "--json"]).returncode, 0)
            self.assertEqual(_run([sys.executable, str(out_test)], env=env).returncode, 0)

            # 2. Malformed manifest / non-dict spec fails closed before writing files
            bad_spec_manifest = tmp_path / "bad_spec_manifest.json"
            bad_spec_manifest.write_text(json.dumps({"rules": [{"kind": "file_invariant", "spec": "bad"}]}), encoding="utf-8")
            blocked_out = tmp_path / "should_not_exist.py"
            res_bad_gen = _run(
                [sys.executable, str(DETERMINISTIFY_SCRIPT), "generate", "--manifest", str(bad_spec_manifest), "--out-script", str(blocked_out)]
            )
            self.assertEqual(res_bad_gen.returncode, 1)
            self.assertIn("ERROR:", res_bad_gen.stderr)
            self.assertFalse(blocked_out.exists())
            with self.assertRaises(ValueError):
                mod.render_validator_script(["not-a-dict"])  # type: ignore[arg-type]
            with self.assertRaises(ValueError):
                mod.render_test_file({"rules": [{"kind": "file_invariant", "spec": None}]})

            # 3. Non-list globs / exclude_globs / exclude_names fail closed at scan time & evaluation time
            for bad_field_payload in (
                {"rules": [{"kind": "regex_ban", "spec": {"globs": "*.txt", "pattern": "x"}}]},
                {"rules": [{"kind": "regex_ban", "spec": {"globs": ["src/*.py"], "exclude_globs": "*.bak", "pattern": "x"}}]},
                {"rules": [{"kind": "file_invariant", "spec": {"glob": "src/*.py", "check": "max_count", "value": 5, "exclude_names": "app.py"}}]},
                {"rules": [{"kind": "markdown_invariant", "spec": {"glob": "*.md", "check": "required_heading", "value": "#", "exclude_names": "README.md"}}]},
            ):
                bad_in = tmp_path / "bad_list_field.json"
                bad_in.write_text(json.dumps(bad_field_payload), encoding="utf-8")
                res_scan = _run([sys.executable, str(DETERMINISTIFY_SCRIPT), "scan", "--input", str(bad_in)])
                self.assertEqual(res_scan.returncode, 1, res_scan.stdout + res_scan.stderr)
                self.assertIn("ERROR:", res_scan.stderr)
                self.assertNotIn("Traceback", res_scan.stderr)

            # 4. forbidden_extensions non-list value fails closed with structured violation (no TypeError)
            bad_ext_rules = [
                {
                    "rule_id": "fi-ext-int",
                    "kind": "file_invariant",
                    "severity": "error",
                    "statement": "int value",
                    "spec": {"path": None, "glob": "src/*", "check": "forbidden_extensions", "value": 123},
                },
                {
                    "rule_id": "fi-ext-str",
                    "kind": "file_invariant",
                    "severity": "error",
                    "statement": "str value",
                    "spec": {"path": None, "glob": "src/*", "check": "forbidden_extensions", "value": ".exe"},
                },
                {
                    "rule_id": "fi-ext-none",
                    "kind": "file_invariant",
                    "severity": "error",
                    "statement": "none value",
                    "spec": {"path": None, "glob": "src/*", "check": "forbidden_extensions", "value": None},
                },
                {
                    "rule_id": "rx-str-globs",
                    "kind": "regex_ban",
                    "severity": "error",
                    "statement": "str globs",
                    "spec": {"globs": "*.txt", "pattern": "x", "mode": "forbid", "flags": ""},
                },
            ]
            for rule in bad_ext_rules:
                res_eval = mod.evaluate_rule(rule, repo)
                self.assertEqual(res_eval["status"], "fail", res_eval)
                self.assertTrue(res_eval["violations"], res_eval)

            ext_script = tmp_path / "gen_bad_ext.py"
            ext_script.write_text(mod.render_validator_script({"rules": bad_ext_rules}), encoding="utf-8")
            res_ext = _run([sys.executable, str(ext_script), "--repo-root", str(repo), "--json"])
            self.assertEqual(res_ext.returncode, 1, res_ext.stdout + res_ext.stderr)
            self.assertNotIn("Traceback", res_ext.stderr)
            ext_payload = json.loads(res_ext.stdout)
            self.assertFalse(ext_payload["ok"])
            self.assertEqual(len(ext_payload["findings"]), len(bad_ext_rules))




if __name__ == "__main__":
    unittest.main()
