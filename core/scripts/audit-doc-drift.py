#!/usr/bin/env python3
"""Executable Doc-to-Code, Locator & CLI Parity Anti-Drift Auditor.

Verifies that authoritative documentation (HARNESS_CARD.md, README.md, AGENTS.md, docs/*.md)
stays strictly synchronized with live source files, AST symbols, CLI flags, and disk metrics:
  1. `path/file.ext:line` locators resolve to existing, in-bounds, non-blank lines.
  2. Documented Python symbols paired with `.py:line` locators exist in AST (`ast.parse`).
  3. Documented `python core/scripts/<script>.py --flag` invocations reference real scripts & flags.
  4. Live catalog metrics in HARNESS_CARD.md (pressure scenario count, validator count) match disk.
"""

from __future__ import annotations

import argparse
import ast
import json
from pathlib import Path
import re
import sys
import tempfile
from typing import Any


REPO_ROOT = Path(__file__).resolve().parents[2]
DEFAULT_DOCS = ("HARNESS_CARD.md", "README.md", "AGENTS.md")

LOCATOR_RE = re.compile(r"`([A-Za-z0-9_./-]+\.[A-Za-z0-9]+):(\d+)`")
CLI_CMD_RE = re.compile(
    r"python(?:\d+)?\s+(core/scripts/[A-Za-z0-9_./-]+\.py)((?:\s+--?[A-Za-z0-9_-]+(?:\s+[A-Za-z0-9_|<>/.-]+)?)*)"
)
FLAG_RE = re.compile(r"(--[A-Za-z0-9_-]+)")
BACKTICK_IDENT_RE = re.compile(r"`([A-Za-z_][A-Za-z0-9_]*)(?:\(\))?`")
PRESSURE_COUNT_RE = re.compile(r"\b(\d+)\s+pressure\s+scenarios?\b|`(\d+)`\s+pressure\s+scenarios?\b", re.IGNORECASE)
PRESSURE_RATIO_RE = re.compile(r"run-pressure-evals\.py\s+--self-test`\s*\(`(\d+)/(\d+)`\)")
VALIDATOR_COUNT_RE = re.compile(r"\*\*(\d+)\*\*\s+Core\s+Validators|total:\s*(\d+)")


def collect_ast_symbols(py_path: Path) -> set[str]:
    """Return all top-level and class-method AST symbol names defined in py_path."""
    tree = ast.parse(py_path.read_text(encoding="utf-8"), filename=str(py_path))
    symbols: set[str] = set()
    for node in ast.walk(tree):
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
            symbols.add(node.name)
        elif isinstance(node, ast.Assign):
            for tgt in node.targets:
                if isinstance(tgt, ast.Name):
                    symbols.add(tgt.id)
        elif isinstance(node, ast.AnnAssign) and isinstance(node.target, ast.Name):
            symbols.add(node.target.id)
    return symbols


def extract_locators(text: str) -> list[tuple[str, int]]:
    """Extract sorted unique `(rel_path, line_number)` pairs from backticked locators."""
    found = {(m.group(1), int(m.group(2))) for m in LOCATOR_RE.finditer(text)}
    return sorted(found)


def extract_cli_invocations(text: str) -> list[tuple[str, list[str]]]:
    """Extract documented `python core/scripts/<name>.py --flags...` commands."""
    results: list[tuple[str, list[str]]] = []
    for m in CLI_CMD_RE.finditer(text):
        script = m.group(1)
        flags = FLAG_RE.findall(m.group(2) or "")
        results.append((script, flags))
    return results


def _should_verify_symbol(tok: str) -> bool:
    """Identify tokens that are clearly Python API/const names (snake_case w/ leading underscore or ALL_CAPS)."""
    if tok.startswith("_") and len(tok) > 2:
        return True
    if tok.isupper() and "_" in tok and len(tok) >= 4:
        return True
    return False


def audit_documentation(repo_root: Path, *, harness_card_name: str = "HARNESS_CARD.md") -> dict[str, Any]:
    """Run all four anti-drift checks and return a structured report."""
    errors: list[str] = []
    hc_path = repo_root / harness_card_name
    if not hc_path.is_file():
        return {
            "passed": False,
            "errors": [f"Missing primary doc: {harness_card_name}"],
            "locators_checked": 0,
            "ast_symbols_checked": 0,
            "cli_invocations_checked": 0,
        }

    hc_text = hc_path.read_text(encoding="utf-8")
    locators = extract_locators(hc_text)
    file_lines_cache: dict[Path, list[str]] = {}
    ast_cache: dict[Path, set[str]] = {}
    ast_symbols_checked = 0

    for rel_file, line_no in locators:
        target = repo_root / rel_file
        if not target.is_file():
            errors.append(f"{harness_card_name}: locator `{rel_file}:{line_no}` points to missing file")
            continue
        lines = file_lines_cache.setdefault(
            target, target.read_text(encoding="utf-8", errors="ignore").splitlines()
        )
        if line_no < 1 or line_no > len(lines):
            errors.append(
                f"{harness_card_name}: locator `{rel_file}:{line_no}` out of bounds (file has {len(lines)} lines)"
            )
            continue
        if not lines[line_no - 1].strip():
            errors.append(f"{harness_card_name}: locator `{rel_file}:{line_no}` points to blank line")

    # Verify explicitly referenced Python symbols alongside .py:line locators in AST
    for idx, line in enumerate(hc_text.splitlines(), 1):
        py_locs = re.findall(r"`([A-Za-z0-9_./-]+\.py):(\d+)`", line)
        if not py_locs:
            continue
        idents = [tok for tok in BACKTICK_IDENT_RE.findall(line) if _should_verify_symbol(tok)]
        if not idents:
            continue
        union_syms: set[str] = set()
        for rel_py, _ in py_locs:
            p = repo_root / rel_py
            if p.is_file():
                union_syms |= ast_cache.setdefault(p, collect_ast_symbols(p))
        for sym in idents:
            ast_symbols_checked += 1
            if sym not in union_syms:
                errors.append(
                    f"{harness_card_name}:{idx}: documented Python symbol `{sym}` not found in AST of {[f for f, _ in py_locs]}"
                )

    # Verify documented CLI scripts and flags across HARNESS_CARD, README, AGENTS
    cli_checked = 0
    docs_to_scan = (harness_card_name, *(d for d in DEFAULT_DOCS if d != harness_card_name))
    for doc_name in docs_to_scan:
        doc_path = repo_root / doc_name
        if not doc_path.is_file():
            continue
        for script_rel, flags in extract_cli_invocations(doc_path.read_text(encoding="utf-8")):
            cli_checked += 1
            sp = repo_root / script_rel
            if not sp.is_file():
                errors.append(f"{doc_name}: documented script `{script_rel}` does not exist")
                continue
            src = sp.read_text(encoding="utf-8", errors="ignore")
            for fl in flags:
                if fl not in src:
                    errors.append(f"{doc_name}: flag `{fl}` documented for `{script_rel}` not found in script")

    # Verify validator script names cited in docs/*.md actually exist in core/scripts/
    docs_dir = repo_root / "docs"
    if docs_dir.is_dir():
        for doc_file in sorted(docs_dir.glob("*.md")):
            doc_text = doc_file.read_text(encoding="utf-8", errors="ignore")
            for ref in set(re.findall(r"`((?:core/scripts/)?validate-[a-z0-9-]+\.py)`", doc_text)):
                script_name = ref.split("/")[-1]
                if not (repo_root / "core" / "scripts" / script_name).is_file():
                    errors.append(f"docs/{doc_file.name}: cited validator `{ref}` does not exist under core/scripts/")

    # Verify live counts (pressure scenarios & validators) match HARNESS_CARD
    ps_dir = repo_root / "tests" / "pressure-scenarios"
    actual_ps_count = (
        len([p for p in ps_dir.glob("*.json") if p.name != "schema.json"])
        if ps_dir.is_dir()
        else 0
    )
    for m in PRESSURE_COUNT_RE.finditer(hc_text):
        cited = int(m.group(1) or m.group(2))
        if cited != actual_ps_count:
            errors.append(f"{harness_card_name}: states {cited} pressure scenarios, disk has {actual_ps_count}")
    for m in PRESSURE_RATIO_RE.finditer(hc_text):
        num, den = int(m.group(1)), int(m.group(2))
        if num != actual_ps_count or den != actual_ps_count:
            errors.append(
                f"{harness_card_name}: pressure ratio ({num}/{den}) disagrees with disk count ({actual_ps_count})"
            )

    val_all = repo_root / "core" / "scripts" / "validate-all.py"
    if val_all.is_file():
        tree = ast.parse(val_all.read_text(encoding="utf-8"))
        actual_val_count = 0
        for node in ast.walk(tree):
            if (
                isinstance(node, ast.Assign)
                and any(isinstance(t, ast.Name) and t.id == "VALIDATORS" for t in node.targets)
                and isinstance(node.value, (ast.Tuple, ast.List))
            ):
                actual_val_count = len(node.value.elts)
                break
        for m in VALIDATOR_COUNT_RE.finditer(hc_text):
            cited = int(m.group(1) or m.group(2))
            if actual_val_count and cited != actual_val_count:
                errors.append(
                    f"{harness_card_name}: states {cited} validators, validate-all.py has {actual_val_count}"
                )

    return {
        "passed": len(errors) == 0,
        "errors": errors,
        "locators_checked": len(locators),
        "ast_symbols_checked": ast_symbols_checked,
        "cli_invocations_checked": cli_checked,
        "pressure_scenarios_on_disk": actual_ps_count,
    }


def run_self_test() -> int:
    """Verify pass on live repo and fail-closed detection on synthetic doc drift."""
    real_res = audit_documentation(REPO_ROOT)
    assert real_res["passed"], f"Live repo doc-drift audit failed: {real_res['errors']}"
    assert real_res["locators_checked"] >= 40, f"Too few locators parsed: {real_res['locators_checked']}"
    assert real_res["ast_symbols_checked"] >= 3, f"Too few AST symbols parsed: {real_res['ast_symbols_checked']}"
    assert real_res["cli_invocations_checked"] >= 10, f"Too few CLI invocations parsed: {real_res['cli_invocations_checked']}"

    with tempfile.TemporaryDirectory() as tmp:
        tmp_root = Path(tmp)
        (tmp_root / "core" / "scripts").mkdir(parents=True)
        (tmp_root / "docs").mkdir(parents=True)
        (tmp_root / "tests" / "pressure-scenarios").mkdir(parents=True)
        (tmp_root / "tests" / "pressure-scenarios" / "ps-01-demo.json").write_text("{}", encoding="utf-8")
        (tmp_root / "core" / "scripts" / "sample.py").write_text(
            "def existing_fn():\n    pass\n# --real-flag\n", encoding="utf-8"
        )
        (tmp_root / "core" / "scripts" / "validate-all.py").write_text(
            "VALIDATORS = ('validate-rules.py',)\n", encoding="utf-8"
        )
        (tmp_root / "docs" / "stale.md").write_text(
            "Audited by `validate-ghost.py`.\n", encoding="utf-8"
        )
        broken_doc = "\n".join([
            "`core/scripts/missing.py:1`",
            "`core/scripts/sample.py:99`",
            "`_missing_fn_helper` at `core/scripts/sample.py:1`",
            "`python core/scripts/sample.py --nonexistent-flag`",
            "Total: 99 pressure scenarios across 1 role.",
        ])
        (tmp_root / "HARNESS_CARD.md").write_text(broken_doc, encoding="utf-8")
        bad_res = audit_documentation(tmp_root)
        assert not bad_res["passed"], "Expected synthetic broken doc to fail audit"
        assert len(bad_res["errors"]) >= 6, f"Expected >=6 drift errors, got {bad_res['errors']}"
        assert any("validate-ghost.py" in e for e in bad_res["errors"]), bad_res["errors"]

    print(
        f"audit-doc-drift self-test PASSED: locators={real_res['locators_checked']}, "
        f"ast_symbols={real_res['ast_symbols_checked']}, cli={real_res['cli_invocations_checked']}."
    )
    return 0


def main() -> int:
    parser = argparse.ArgumentParser(description="Audit documentation locators, AST symbols, CLI flags, and metrics.")
    parser.add_argument("--format", choices=("text", "json"), default="text", help="Output format")
    parser.add_argument("--self-test", action="store_true", help="Run built-in anti-drift self-test")
    args = parser.parse_args()

    if args.self_test:
        return run_self_test()

    report = audit_documentation(REPO_ROOT)
    if args.format == "json":
        print(json.dumps(report, indent=2))
    else:
        if report["passed"]:
            print(
                f"Doc-drift audit passed: {report['locators_checked']} locators, "
                f"{report['ast_symbols_checked']} AST symbols, {report['cli_invocations_checked']} CLI invocations verified."
            )
        else:
            print("Doc-drift audit FAILED:")
            for err in report["errors"]:
                print(f"- {err}")
    return 0 if report["passed"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
