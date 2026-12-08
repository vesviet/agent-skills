#!/usr/bin/env python3
"""Validate governance section coverage on all core and overlay skills."""

from __future__ import annotations

import re
import sys

from common import ROOT, collect_skill_files, strip_fenced_blocks

REQUIRED_SECTIONS = (
    "Failure Modes",
    "Output Contracts",
    "Security Guardrails",
    "Common Rationalizations",
    "Red Flags",
)


def missing_sections(body: str) -> list[str]:
    text = strip_fenced_blocks(body)
    return [
        section
        for section in REQUIRED_SECTIONS
        if not re.search(rf"(?m)^#{{2,3}} {re.escape(section)}\b", text)
    ]


def duplicate_rationalization_table(body: str) -> bool:
    text = strip_fenced_blocks(body)
    has_rat = re.search(r"(?m)^## Common Rationalizations\s*\n", text)
    m_rf = re.search(r"(?ms)^## Red Flags\s*\n(.*?)(?=\n## |\Z)", text)
    if has_rat and m_rf:
        rf_body = m_rf.group(1)
        if "Rationalization Thought" in rf_body or re.search(r"(?m)^\|[\s:-]+\|", rf_body):
            return True
    return False


def unreferenced_companions(skill_path, text: str) -> list[str]:
    skill_dir = skill_path.parent
    unref: list[str] = []
    for subdir in ("references", "examples", "scripts"):
        sub_path = skill_dir / subdir
        if not sub_path.is_dir():
            continue
        for item in sorted(sub_path.rglob("*")):
            if not item.is_file() or "__pycache__" in item.parts or item.suffix == ".pyc":
                continue
            rel_posix = item.relative_to(skill_dir).as_posix()
            if rel_posix not in text and item.name not in text:
                unref.append(rel_posix)
    return unref


def main() -> int:
    errors: list[str] = []
    checked = 0
    for path in collect_skill_files():
        checked += 1
        text = path.read_text(encoding="utf-8")
        missing = missing_sections(text)
        if missing:
            errors.append(f"{path.relative_to(ROOT)}: missing {', '.join(missing)}")
        if duplicate_rationalization_table(text):
            errors.append(f"{path.relative_to(ROOT)}: duplicate rationalization table inside Red Flags")
        for u in unreferenced_companions(path, text):
            errors.append(f"{path.relative_to(ROOT)}: unreferenced companion file: {u}")

    if errors:
        print(f"Skill governance validation failed in {len(errors)}/{checked} skills:")
        for e in errors:
            print(f"- {e}")
        return 1

    print(f"Skill-sections validation passed: {checked} skills carry all required governance sections.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
