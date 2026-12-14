"""Per-repo harness profile scoping and preset tests."""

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


class TestProfileScoping(unittest.TestCase):
    """F8: Per-repo harness profile scoping & presets."""

    @classmethod
    def setUpClass(cls) -> None:
        cls.mod = _load_module("profile_scope_mod", PROFILE_SCOPE_SCRIPT)

    def test_presets_schema_and_live_catalog_parity(self) -> None:
        data = json.loads(PRESETS_PATH.read_text(encoding="utf-8"))
        self.assertEqual(data.get("schema_version"), "1.0")
        presets = data.get("presets", {})
        expected = {"review", "security-audit", "debug", "backend-api", "frontend-ui", "architect", "full", "core-10", "frontier-minimal"}
        self.assertEqual(set(presets.keys()), expected)

        catalog = self.mod.discover_catalog(REPO_ROOT)
        self.assertEqual(len(catalog["roles"]), 40)
        self.assertEqual(len(catalog["skills"]), 199)
        self.assertEqual(len(catalog["taxonomies"]), 22)

        for name, pdata in presets.items():
            self.assertIn("description", pdata)
            self.assertIn(pdata["hook_profile"], {"minimal", "standard", "strict"})
            self.mod.validate_catalog_entries(
                pdata["roles"],
                pdata["skills"],
                pdata["taxonomies"],
                pdata["hook_profile"],
                None,
                catalog,
                f"preset {name}",
            )
            if name != "full":
                reduction = 1.0 - len(pdata["skills"]) / len(catalog["skills"])
                self.assertGreaterEqual(reduction, 0.85, f"Preset {name} reduction < 85%: {reduction:.3f}")

        full = presets["full"]
        self.assertEqual(len(full["roles"]), 40)
        self.assertEqual(len(full["skills"]), 199)
        self.assertEqual(len(full["taxonomies"]), 22)

    def test_cli_self_test_and_list_presets(self) -> None:
        res_st = _run([sys.executable, str(PROFILE_SCOPE_SCRIPT), "--self-test"])
        self.assertEqual(res_st.returncode, 0, res_st.stdout + res_st.stderr)

        res_lp = _run([sys.executable, str(PROFILE_SCOPE_SCRIPT), "--list-presets", "--json"])
        self.assertEqual(res_lp.returncode, 0, res_lp.stderr)
        payload = json.loads(res_lp.stdout)
        self.assertEqual(payload["total_catalog_skills"], 199)
        self.assertEqual(len(payload["presets"]), 9)

        res_ba = _run([sys.executable, str(PROFILE_SCOPE_SCRIPT), "--preset", "backend-api", "--resolve", "--json"])
        self.assertEqual(res_ba.returncode, 0, res_ba.stderr)
        resolved = json.loads(res_ba.stdout)
        self.assertEqual(resolved["preset"], "backend-api")
        self.assertIn("add-api-endpoint", resolved["skills"])
        self.assertGreater(resolved["counts"]["reduction_pct"], 85.0)
        for sk, rel in resolved["skill_paths"].items():
            self.assertTrue((REPO_ROOT / rel).is_file(), f"Missing skill path for {sk}: {rel}")

    def test_config_precedence_exclusions_and_stdlib_yaml(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            tmp_path = Path(tmp)
            cfg = tmp_path / ".agent-skills.yaml"
            cfg.write_text(
                "\n".join(
                    [
                        "# Sample config",
                        "profile: review # comment",
                        "target: cursor",
                        "hook_profile: strict",
                        'skills: ["write-tests", "commit-code"]',
                        "roles:",
                        "  - backend-developer",
                        "exclude_skills:",
                        "  - design-review",
                        "taxonomies: []",
                    ]
                ),
                encoding="utf-8",
            )
            parsed = self.mod.load_yaml_config(cfg, force_stdlib=True)
            self.assertEqual(parsed["profile"], "review")
            self.assertEqual(parsed["skills"], ["write-tests", "commit-code"])
            self.assertEqual(parsed["roles"], ["backend-developer"])
            self.assertEqual(parsed["taxonomies"], [])

            # Auto-detected from cwd
            res_auto = _run([sys.executable, str(PROFILE_SCOPE_SCRIPT), "--resolve", "--json"], cwd=tmp_path)
            self.assertEqual(res_auto.returncode, 0, res_auto.stderr)
            d_auto = json.loads(res_auto.stdout)
            self.assertEqual(d_auto["preset"], "review")
            self.assertEqual(d_auto["target"], "cursor")
            self.assertEqual(d_auto["hook_profile"], "strict")
            self.assertIn("write-tests", d_auto["skills"])
            self.assertNotIn("design-review", d_auto["skills"])
            self.assertIn("backend-developer", d_auto["roles"])

            # --preset overrides config profile
            res_ovr = _run(
                [sys.executable, str(PROFILE_SCOPE_SCRIPT), "--preset", "debug", "--config", str(cfg), "--resolve", "--json"]
            )
            self.assertEqual(res_ovr.returncode, 0, res_ovr.stderr)
            d_ovr = json.loads(res_ovr.stdout)
            self.assertEqual(d_ovr["preset"], "debug")
            self.assertIn("systematic-debugging", d_ovr["skills"])

    def test_fail_closed_invalid_inputs(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            tmp_path = Path(tmp)
            cases = [
                (["--preset", "not-a-preset", "--resolve"], 1),
                (["--config", str(tmp_path / "missing.yaml"), "--resolve"], 1),
            ]
            for extra, expected_code in cases:
                res = _run([sys.executable, str(PROFILE_SCOPE_SCRIPT), *extra])
                self.assertEqual(res.returncode, expected_code, f"Failed case {extra}: {res.stdout} {res.stderr}")

            for idx, bad_yaml in enumerate(
                [
                    "skills: [nonexistent-skill-123]\n",
                    "roles: [nonexistent-role-123]\n",
                    "taxonomies: [nonexistent-tax-123]\n",
                    "hook_profile: ultra\n",
                    "target: unknown-ide\n",
                    "preset: review\nprofile: debug\n",
                ]
            ):
                p = tmp_path / f"bad_{idx}.yaml"
                p.write_text(bad_yaml, encoding="utf-8")
                res = _run([sys.executable, str(PROFILE_SCOPE_SCRIPT), "--config", str(p), "--resolve"])
                self.assertEqual(res.returncode, 1, f"Expected exit 1 for {bad_yaml!r}, got {res.returncode}")

            bad_syntax = tmp_path / "bad_syntax.yaml"
            bad_syntax.write_text("skills: [unclosed\n", encoding="utf-8")
            res_syn = _run([sys.executable, str(PROFILE_SCOPE_SCRIPT), "--config", str(bad_syntax), "--resolve"])
            self.assertEqual(res_syn.returncode, 2)

    def test_non_utf8_yaml_markers_multiline_and_unknown_keys(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            tmp_path = Path(tmp)

            # Non-UTF-8 config emits JSON error and exits 2 without traceback
            non_utf8 = tmp_path / "non_utf8.yaml"
            non_utf8.write_bytes(b"\xff\xfe\x00\x00preset: debug\n")
            res_bin = _run([sys.executable, str(PROFILE_SCOPE_SCRIPT), "--config", str(non_utf8), "--resolve", "--json"])
            self.assertEqual(res_bin.returncode, 2, res_bin.stderr)
            self.assertNotIn("Traceback", res_bin.stderr)
            err_payload = json.loads(res_bin.stdout)
            self.assertFalse(err_payload["ok"])

            # Document markers (--- / ...) and multiline flow list in stdlib parser
            multi = tmp_path / "multiline.yaml"
            multi.write_text(
                "\n".join(
                    [
                        "---",
                        "preset: review",
                        "skills: [",
                        "  review-code, # trailing inline comment",
                        '  "review-service",',
                        "]",
                        "...",
                    ]
                ),
                encoding="utf-8",
            )
            parsed = self.mod.load_yaml_config(multi, force_stdlib=True)
            self.assertEqual(parsed["preset"], "review")
            self.assertEqual(parsed["skills"], ["review-code", "review-service"])
            resolved = self.mod.resolve_scope(
                repo_root=REPO_ROOT,
                presets_path=PRESETS_PATH,
                config_path=multi,
                explicit_config=True,
                force_stdlib_yaml=True,
            )
            self.assertIn("review-service", resolved["skills"])

            # Unknown top-level key and unknown exclude_skills fail closed (exit 1)
            for bad_yaml in (
                "skill: [review-code]\n",
                "presets: review\n",
                "preset: review\nexclude_skills: [nonexistent-skill-xyz]\n",
            ):
                p = tmp_path / "unknown_key.yaml"
                p.write_text(bad_yaml, encoding="utf-8")
                res_unk = _run([sys.executable, str(PROFILE_SCOPE_SCRIPT), "--config", str(p), "--resolve", "--json"])
                self.assertEqual(res_unk.returncode, 1, f"Expected exit 1 for {bad_yaml!r}: {res_unk.stdout} {res_unk.stderr}")
                self.assertFalse(json.loads(res_unk.stdout)["ok"])

    def test_stdlib_yaml_rejects_malformed_quotes_and_flow_lists(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            tmp_path = Path(tmp)
            for idx, bad_yaml in enumerate(
                [
                    'preset: "rev"iew"\n',
                    "preset: 'rev'iew'\n",
                    'skills: ["write-tests" "review-code"]\n',
                    'skills: [write-tests "review-code"]\n',
                    'skills: ["write-tests", , "review-code"]\n',
                ]
            ):
                p = tmp_path / f"malformed_{idx}.yaml"
                p.write_text(bad_yaml, encoding="utf-8")
                with self.assertRaises(self.mod.YamlParseError, msg=f"Expected YamlParseError for {bad_yaml!r}"):
                    self.mod.load_yaml_config(p, force_stdlib=True)
                res = _run([sys.executable, str(PROFILE_SCOPE_SCRIPT), "--config", str(p), "--resolve", "--json"])
                self.assertIn(res.returncode, (1, 2), f"Expected non-zero fail-closed exit for {bad_yaml!r}: {res.stdout} {res.stderr}")
                self.assertNotIn("Traceback", res.stderr)

    def test_stdlib_yaml_handles_utf8_bom_and_rejects_extra_flow_brackets(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            tmp_path = Path(tmp)
            bom_cfg = tmp_path / "bom.yaml"
            bom_cfg.write_text("\ufeffpreset: review\r\nskills: [write-tests]\r\n", encoding="utf-8")

            parsed_stdlib = self.mod.load_yaml_config(bom_cfg, force_stdlib=True)
            self.assertEqual(parsed_stdlib, {"preset": "review", "skills": ["write-tests"]})

            res_cli = _run([sys.executable, str(PROFILE_SCOPE_SCRIPT), "--config", str(bom_cfg), "--resolve", "--json"])
            self.assertEqual(res_cli.returncode, 0, res_cli.stdout + res_cli.stderr)
            self.assertEqual(json.loads(res_cli.stdout)["preset"], "review")

            for bad_flow, expected_codes in (
                ("skills: [write-tests] [review-code]\n", (2,)),
                ("skills: [[write-tests]]\n", (1, 2)),
            ):
                p = tmp_path / "bad_flow.yaml"
                p.write_text(bad_flow, encoding="utf-8")
                with self.assertRaises(self.mod.YamlParseError, msg=f"Expected YamlParseError for {bad_flow!r}"):
                    self.mod.load_yaml_config(p, force_stdlib=True)
                res_bad = _run([sys.executable, str(PROFILE_SCOPE_SCRIPT), "--config", str(p), "--resolve", "--json"])
                self.assertIn(res_bad.returncode, expected_codes, res_bad.stdout + res_bad.stderr)

            # Quoted brackets inside flow lists remain valid
            quoted_cfg = tmp_path / "quoted.yaml"
            quoted_cfg.write_text('skills: ["[a]", "[b]"]\n', encoding="utf-8")
            self.assertEqual(self.mod.load_yaml_config(quoted_cfg, force_stdlib=True)["skills"], ["[a]", "[b]"])




if __name__ == "__main__":
    unittest.main()
