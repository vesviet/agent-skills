#!/usr/bin/env python3
"""Executable Doc-to-Code, Locator & Symbol Anti-Drift Tests.

Adapts Graphify's executable documentation verification pattern:
- Guards against vacuous/broken regexes (meta-guard assertions).
- Verifies every `path/file.ext:line` locator in HARNESS_CARD.md resolves to an existing non-blank line.
- Verifies Python AST symbol existence and CLI flag parity across documented invocations.
- Verifies live disk counts (pressure scenarios, validators) match HARNESS_CARD.md.
"""

from __future__ import annotations

import importlib.util
import json
from pathlib import Path
import subprocess
import sys
import unittest

REPO_ROOT = Path(__file__).resolve().parent.parent
AUDIT_SCRIPT = REPO_ROOT / "core" / "scripts" / "audit-doc-drift.py"
HARNESS_CARD = REPO_ROOT / "HARNESS_CARD.md"


def _load_auditor():
    spec = importlib.util.spec_from_file_location("audit_doc_drift", AUDIT_SCRIPT)
    assert spec is not None and spec.loader is not None
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


class TestDocsSymbolIntegrity(unittest.TestCase):
    """Verify HARNESS_CARD.md and top-level doc commands match live code and AST."""

    @classmethod
    def setUpClass(cls) -> None:
        cls.auditor = _load_auditor()
        cls.hc_text = HARNESS_CARD.read_text(encoding="utf-8")

    def test_01_parsers_are_not_vacuous(self) -> None:
        """Meta-guard: ensure locator and CLI parsers extract expected baseline anchors."""
        locators = self.auditor.extract_locators(self.hc_text)
        self.assertGreaterEqual(len(locators), 40, f"Too few locators parsed: {len(locators)}")

        files_seen = {f for f, _ in locators}
        for anchor in (
            "core/scripts/validate-all.py",
            "core/scripts/hooks/check-policy.py",
            "bin/agent-skills.mjs",
        ):
            self.assertIn(anchor, files_seen, f"Missing expected anchor file in locators: {anchor}")

        clis = self.auditor.extract_cli_invocations(self.hc_text)
        self.assertGreaterEqual(len(clis), 6, f"Too few CLI commands parsed from HARNESS_CARD: {len(clis)}")

    def test_02_all_harness_card_locators_and_symbols_valid(self) -> None:
        """All locators, AST symbols, CLI flags, and disk counts in HARNESS_CARD must pass."""
        report = self.auditor.audit_documentation(REPO_ROOT)
        self.assertTrue(report["passed"], f"Doc drift detected:\n" + "\n".join(report["errors"]))
        self.assertGreaterEqual(report["ast_symbols_checked"], 3)

    def test_03_documented_python_symbols_exist_via_ast(self) -> None:
        """Spot-check critical Python symbols cited in docs exist in AST."""
        expected = [
            ("core/scripts/profile-scope.py", "_parse_yaml_minimal"),
            ("core/scripts/validate-policies.py", "NEVER_ALLOWED"),
            ("core/scripts/validate-policies.py", "ALWAYS_DENIED"),
            ("core/scripts/validate-all.py", "VALIDATORS"),
        ]
        for rel_py, sym in expected:
            syms = self.auditor.collect_ast_symbols(REPO_ROOT / rel_py)
            self.assertIn(sym, syms, f"Symbol `{sym}` missing from `{rel_py}` AST")

    def test_04_audit_doc_drift_cli_and_self_test(self) -> None:
        """CLI `--self-test` and `--format json` must exit 0."""
        for extra in (["--self-test"], ["--format", "json"]):
            proc = subprocess.run(
                [sys.executable, str(AUDIT_SCRIPT), *extra],
                cwd=str(REPO_ROOT),
                capture_output=True,
                text=True,
                check=False,
            )
            self.assertEqual(proc.returncode, 0, proc.stderr + proc.stdout)
            if "--format" in extra:
                data = json.loads(proc.stdout)
                self.assertTrue(data["passed"], data)


if __name__ == "__main__":
    unittest.main()
