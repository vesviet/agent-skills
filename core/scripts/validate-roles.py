#!/usr/bin/env python3
"""Validate role definitions and role-to-skill mappings."""

from __future__ import annotations

import re
import sys
from pathlib import Path

from common import (
    ROOT,
    CORE_ROOT,
    bullet_count,
    collect_skill_names,
    section_text,
    slug,
    strip_fenced_blocks,
)


ROLE_ROOT = CORE_ROOT / "roles"
WORKFLOWS_ROOT = CORE_ROOT / "workflows"

REQUIRED_SECTIONS = (
    "## Principal Expectations",
    "## Use This Role When",
    "## Core Responsibilities",
    "## Inputs Required",
    "## Outputs Produced",
    "## Deliverable Routing",
    "## Decision Boundaries",
    "## Role Boundaries",
    "## Collaboration",
    "## Guardrails",
    "## Skill Toolbox",
    "### Primary Skills",
    "### Supporting Skills (use when collaborating)",
    "## Output Template",
    "## Review Checklist",
    "## Anti-Patterns To Reject",
    "## Role Handoff",
    "## Definition Of Done",
)

MIN_ITEMS = {
    "## Principal Expectations": 4,
    "## Use This Role When": 3,
    "## Core Responsibilities": 4,
    "## Inputs Required": 4,
    "## Outputs Produced": 4,
    "## Decision Boundaries": 3,
    "## Collaboration": 3,
    "## Guardrails": 3,
    "### Primary Skills": 1,
    "## Review Checklist": 5,
    "## Anti-Patterns To Reject": 4,
    "## Role Handoff": 3,
    "## Definition Of Done": 4,
}

ROLE_SLUG_ALIASES = {
    "sre": {"site-reliability-engineer"},
    "site-reliability-engineer": {"sre"},
}

REQUIRED_UNIVERSAL_LOCKS = (
    ("BOUNDARY", re.compile(r"-\s+\*\*BOUNDARY(?:\s+LOCK|-LOCK)?\*\*", re.I)),
    ("SECURITY", re.compile(r"-\s+\*\*(?:AGENTIC-)?SECURITY(?:\s+LOCK|-LOCK)?\*\*", re.I)),
    ("AST10-SKILL-SECURITY", re.compile(r"-\s+\*\*AST10-SKILL-SECURITY(?:\s+LOCK|-LOCK)?\*\*", re.I)),
    ("LETHAL-TRIFECTA", re.compile(r"-\s+\*\*LETHAL[- ]TRIFECTA(?:\s+LOCK|-LOCK)?\*\*", re.I)),
    ("IRREVERSIBLE-ACTION", re.compile(r"-\s+\*\*IRREVERSIBLE[- ]ACTION(?:\s+LOCK|-LOCK)?\*\*", re.I)),
    ("MINIMAL-FOOTPRINT", re.compile(r"-\s+\*\*MINIMAL[- ]FOOTPRINT(?:\s+LOCK|-LOCK)?\*\*", re.I)),
    ("LEAST-AGENCY", re.compile(r"-\s+\*\*LEAST[- ]AGENCY(?:\s+LOCK|-LOCK)?\*\*", re.I)),
)


def equivalent_role_slug(left: str, right: str) -> bool:
    return left == right or right in ROLE_SLUG_ALIASES.get(left, set())


def collect_workflow_names() -> set[str]:
    return {
        path.stem
        for path in WORKFLOWS_ROOT.glob("*.md")
        if path.name != "README.md"
    }


def role_files() -> list[Path]:
    return sorted(
        path
        for path in ROLE_ROOT.glob("*.md")
        if path.name not in {"README.md", "role-standard.md"}
    )


def validate_role(path: Path, known_skills: set[str]) -> list[str]:
    rel = path.relative_to(ROOT)
    body = path.read_text(encoding="utf-8")
    errors: list[str] = []

    body_without_fences = strip_fenced_blocks(body)
    h1_lines = [line for line in body_without_fences.splitlines() if line.startswith("# ")]
    if len(h1_lines) != 1:
        errors.append("must contain exactly one H1 role title")
    elif not equivalent_role_slug(path.stem, slug(h1_lines[0].lstrip("# "))):
        errors.append(f"H1 title does not match filename: {h1_lines[0]}")

    if not re.search(r"(?m)^Mission: .+", body):
        errors.append("missing Mission line")
    if not re.search(r"(?m)^Level: .+", body):
        errors.append("missing Level line")
    if "This role must follow [role-standard](role-standard.md) first." not in body:
        errors.append("missing mandatory role-standard reference")

    last_index = -1
    for section in REQUIRED_SECTIONS:
        index = body.find(section)
        if index == -1:
            errors.append(f"missing required section: {section}")
            continue
        if index < last_index:
            errors.append(f"section out of order: {section}")
        last_index = index

    if not re.search(r"(?m)^##\s+Failure Modes\b", body_without_fences):
        errors.append("missing required H2 section: ## Failure Modes")

    overlays_pos = body.find("## Optional Overlays")
    dod_pos = body.find("## Definition Of Done")
    if overlays_pos != -1 and dod_pos != -1 and overlays_pos < dod_pos:
        errors.append("## Optional Overlays must appear after ## Definition Of Done per role-standard.md")

    for section, minimum in MIN_ITEMS.items():
        content = section_text(body, section, level_aware=True)
        if content and bullet_count(content) < minimum:
            errors.append(f"{section} should contain at least {minimum} bullet items")

    guardrails_text = section_text(body, "## Guardrails", level_aware=True)
    if "## Guardrails" in body and guardrails_text:
        locks = re.findall(r"(?m)^-\s+\*\*([A-Z0-9_\-\s\(\)]+LOCK)\*\*:", guardrails_text)
        lock_count = len(locks)
        if lock_count < 12:
            errors.append(f"Guardrails lock count {lock_count} < 12 (minimum density violation)")
        elif lock_count > 24:
            errors.append(f"Guardrails lock count {lock_count} > 24 (maximum density violation)")

        for lock_name, pattern in REQUIRED_UNIVERSAL_LOCKS:
            if not pattern.search(guardrails_text):
                errors.append(f"missing universal guardrail lock: {lock_name} LOCK")

    output_template = section_text(body, "## Output Template", level_aware=True)
    if "## Output Template" in body and "```markdown" not in output_template:
        errors.append("Output Template should include a markdown fenced template")

    deliverable_routing = section_text(body, "## Deliverable Routing", level_aware=True)
    if "## Deliverable Routing" in body and "| Situation |" not in deliverable_routing:
        errors.append("Deliverable Routing should include a '| Situation |' routing table")

    role_boundaries = section_text(body, "## Role Boundaries", level_aware=True)
    if "## Role Boundaries" in body and ("| Role |" not in role_boundaries or "| Owns |" not in role_boundaries):
        errors.append("Role Boundaries should include a '| Role | Owns | Does not own |' table")

    footer_lines = [
        line for line in strip_fenced_blocks(body).splitlines()
        if re.match(r"(?m)^\s*Last updated:", line)
    ]
    if len(footer_lines) != 1:
        errors.append(f"footer 'Last updated:' must appear exactly once, found {len(footer_lines)}")
    else:
        if not re.match(r"^Last updated: \d{4}-\d{2}-\d{2}$", footer_lines[0].strip()):
            errors.append("footer must use the exact form 'Last updated: YYYY-MM-DD'")
        non_empty = [line for line in body.splitlines() if line.strip()]
        if not non_empty or non_empty[-1].strip() != footer_lines[0].strip():
            errors.append("footer 'Last updated:' must be the final non-empty line of the role file")

    primary = re.findall(r"(?m)^- `([a-z0-9-]+)`", section_text(body, "### Primary Skills", level_aware=True))
    supporting = re.findall(r"(?m)^- `([a-z0-9-]+)`", section_text(body, "### Supporting Skills (use when collaborating)", level_aware=True))

    if not primary:
        errors.append("must define at least one Primary Skill")
    for skill in primary + supporting:
        if skill not in known_skills:
            errors.append(f"references unknown skill: {skill}")
    overlap = set(primary).intersection(supporting)
    for skill in sorted(overlap):
        errors.append(f"skill appears in both primary and supporting toolbox: {skill}")

    return [f"{rel}: {error}" for error in errors]


def validate_readme(role_paths: list[Path], workflows: set[str]) -> list[str]:
    path = ROLE_ROOT / "README.md"
    body = path.read_text(encoding="utf-8")
    errors: list[str] = []

    for role_path in role_paths:
        expected_link = f"[{role_path.stem}]({role_path.name})"
        if expected_link not in body:
            errors.append(f"core/roles/README.md: missing role listing for {role_path.name}")

    table_lines = [
        line for line in body.splitlines()
        if line.startswith("| ") and "`/" in line
    ]
    mapped_roles: set[str] = set()
    for line in table_lines:
        cells = [cell.strip() for cell in line.strip("|").split("|")]
        if len(cells) < 2:
            continue
        mapped_roles.add(slug(cells[0]))
        for workflow in re.findall(r"`/([a-z0-9-]+)`", cells[1]):
            if workflow not in workflows:
                errors.append(f"core/roles/README.md: unknown workflow reference: /{workflow}")

    for role_path in role_paths:
        h1 = role_path.read_text(encoding="utf-8").splitlines()[0].lstrip("# ")
        h1_slug = slug(h1)
        if not any(equivalent_role_slug(mapped, h1_slug) for mapped in mapped_roles):
            errors.append(f"core/roles/README.md: missing workflow mapping for {h1}")

    if "## Role Authoring Standard" not in body:
        errors.append("core/roles/README.md: missing Role Authoring Standard section")
    if "## Validation Gate" not in body:
        errors.append("core/roles/README.md: missing Validation Gate section")

    return errors


def main() -> int:
    known_skills = collect_skill_names()
    workflows = collect_workflow_names()
    roles = role_files()
    errors: list[str] = []

    if not roles:
        errors.append("no role files found")
    if not known_skills:
        errors.append("no skills found for toolbox validation")

    for path in roles:
        errors.extend(validate_role(path, known_skills))

    errors.extend(validate_readme(roles, workflows))

    if errors:
        print("Role validation failed:")
        for error in errors:
            print(f"- {error}")
        return 1

    print(f"Role validation passed: {len(roles)} roles checked.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
