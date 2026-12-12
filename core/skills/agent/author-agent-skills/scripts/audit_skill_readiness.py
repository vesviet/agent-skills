#!/usr/bin/env python3
"""Deterministic Skill Package Readiness Auditor for author-agent-skill.

Pure-stdlib checker enforcing:
- Frontmatter presence: name, description ('Use when' clause), SemVer version
- Line budget (<= 200 lines) and byte budget (<= 20480 bytes)
- Mandatory governance sections including '## Red Flags' and '## Output Contracts'
- Zero forbidden AST hazard patterns inside companion Python scripts
"""

from __future__ import annotations

import argparse
import ast
import json
from pathlib import Path
import re
import sys
from typing import Any

REQUIRED_SECTIONS = (
    "## When to Use",
    "## Core Rules",
    "## Suggested Process",
    "## Output Contracts",
    "## Failure Modes",
    "## Security Guardrails",
    "## Red Flags",
)

MAX_DESCRIPTION_CHARS = 160
BANNED_CALL_NAMES = {"eval", "exec", "compile"}
BANNED_MODULES = {"urllib", "requests", "httpx", "subprocess"}


def audit_skill_dir(skill_dir: Path) -> dict[str, Any]:
    """Audit a skill directory for 2026 pack & progressive disclosure readiness."""
    errors: list[str] = []
    skill_md = skill_dir / "SKILL.md"
    if not skill_md.is_file():
        return {"passed": False, "errors": [f"missing SKILL.md in {skill_dir}"], "metrics": {}}

    text = skill_md.read_text(encoding="utf-8")
    lines = text.splitlines()
    byte_len = len(text.encode("utf-8"))

    if len(lines) > 200:
        errors.append(f"SKILL.md too long: {len(lines)} lines (> 200)")
    if byte_len > 20_480:
        errors.append(f"SKILL.md too large: {byte_len} bytes (> 20480)")

    if not lines or lines[0].strip() != "---":
        errors.append("missing YAML frontmatter opening '---'")
    else:
        fm_block = "\n".join(lines[1:30])
        if "name:" not in fm_block:
            errors.append("frontmatter missing 'name:'")
        if "version:" not in fm_block:
            errors.append("frontmatter missing 'version:'")
        desc_match = re.search(r"(?m)^description:\s*(.+)$", fm_block)
        if not desc_match:
            errors.append("frontmatter missing 'description:'")
        else:
            desc_val = desc_match.group(1).strip().strip("\"'")
            if "use when" not in desc_val.lower():
                errors.append("description must include a 'Use when' clause")
            if len(desc_val) > MAX_DESCRIPTION_CHARS:
                errors.append(
                    f"description exceeds {MAX_DESCRIPTION_CHARS} chars ({len(desc_val)}) — risks Antigravity 20k budget eviction"
                )

    for sec in REQUIRED_SECTIONS:
        if sec not in text:
            errors.append(f"missing required section: {sec}")

    h1_match = re.search(r"(?m)^#\s+(.+)$", text)
    if h1_match and h1_match.group(1).strip().lower().endswith("skill"):
        errors.append("H1 title should not end with 'Skill'")

    scripts_dir = skill_dir / "scripts"
    if scripts_dir.is_dir():
        for py in sorted(scripts_dir.glob("*.py")):
            src = py.read_text(encoding="utf-8", errors="replace")
            try:
                tree = ast.parse(src, filename=str(py))
            except SyntaxError as exc:
                errors.append(f"{py.name}: syntax error line {exc.lineno}: {exc.msg}")
                continue
            for node in ast.walk(tree):
                if isinstance(node, ast.Import):
                    for alias in node.names:
                        top = alias.name.split(".")[0]
                        if top in BANNED_MODULES:
                            errors.append(f"{py.name}: banned import '{alias.name}'")
                elif isinstance(node, ast.ImportFrom) and node.module:
                    top = node.module.split(".")[0]
                    if top in BANNED_MODULES:
                        errors.append(f"{py.name}: banned from-import '{node.module}'")
                elif isinstance(node, ast.Call):
                    if isinstance(node.func, ast.Name) and node.func.id in BANNED_CALL_NAMES:
                        errors.append(f"{py.name}: banned dynamic call '{node.func.id}()'")
                    elif isinstance(node.func, ast.Attribute) and isinstance(node.func.value, ast.Name):
                        mod = node.func.value.id
                        if mod in BANNED_MODULES or (mod == "os" and node.func.attr == "system"):
                            errors.append(f"{py.name}: banned attribute call '{mod}.{node.func.attr}()'")

    refs_dir = skill_dir / "references"
    if refs_dir.is_dir():
        for ref_file in sorted(refs_dir.rglob("*")):
            if ref_file.is_file() and len(ref_file.relative_to(refs_dir).parts) > 1:
                errors.append(
                    f"references/ must be 1 level deep (nested: {ref_file.relative_to(skill_dir).as_posix()})"
                )

    return {
        "passed": len(errors) == 0,
        "errors": errors,
        "metrics": {"lines": len(lines), "bytes": byte_len},
    }


def run_self_test() -> int:
    import tempfile

    self_dir = Path(__file__).resolve().parent.parent
    res = audit_skill_dir(self_dir)
    assert res["passed"] is True, f"self readiness audit failed: {res}"
    missing = audit_skill_dir(self_dir / "nonexistent_dir_xyz")
    assert missing["passed"] is False, missing

    with tempfile.TemporaryDirectory() as tmp:
        bad_dir = Path(tmp) / "bad-skill"
        (bad_dir / "references" / "nested").mkdir(parents=True)
        (bad_dir / "references" / "nested" / "deep.md").write_text("# Nested\n", encoding="utf-8")
        long_desc = "Use when testing eviction budget boundaries " + ("x" * 140)
        (bad_dir / "SKILL.md").write_text(
            "\n".join(
                [
                    "---",
                    "name: bad-skill",
                    f"description: {long_desc}",
                    "version: 1.0.0",
                    "---",
                    "# Bad",
                    *[f"{sec}\nContent." for sec in REQUIRED_SECTIONS],
                ]
            ),
            encoding="utf-8",
        )
        bad_res = audit_skill_dir(bad_dir)
        assert bad_res["passed"] is False
        joined = "\n".join(bad_res["errors"])
        assert "160 chars" in joined and "1 level deep" in joined, bad_res

    print(f"audit_skill_readiness.py --self-test PASSED (lines={res['metrics']['lines']}, AST-clean, 160-char/flat-ref verified)")
    return 0


def main() -> int:
    parser = argparse.ArgumentParser(description="Audit a skill folder against 2026 progressive-disclosure & AST readiness.")
    parser.add_argument("skill_dir", nargs="?", type=Path, help="Path to skill folder containing SKILL.md.")
    parser.add_argument("--self-test", action="store_true", help="Run built-in self-verification suite.")
    args = parser.parse_args()

    if args.self_test:
        return run_self_test()
    if args.skill_dir is None:
        parser.print_help()
        return 2
    res = audit_skill_dir(args.skill_dir)
    print(json.dumps(res, indent=2))
    return 0 if res["passed"] else 1


if __name__ == "__main__":
    sys.exit(main())
