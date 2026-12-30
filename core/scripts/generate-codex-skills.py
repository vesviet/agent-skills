#!/usr/bin/env python3
"""Generate OpenAI Codex skill descriptors (agents/openai.yaml) for all skills.

Ensures 100% of skills in core/skills/ and overlays/*/skills/ can be invoked via
$skill-name in Codex CLI. Run with --check to verify all descriptors without writing.
"""

from __future__ import annotations

import argparse
import re
import sys
from pathlib import Path

from common import ROOT, collect_skill_files, parse_frontmatter

ACRONYMS = {
    "a2a": "A2A",
    "ai": "AI",
    "api": "API",
    "ast": "AST",
    "aws": "AWS",
    "b2b": "B2B",
    "cd": "CD",
    "chdb": "chDB",
    "ci": "CI",
    "db": "DB",
    "depin": "DePIN",
    "docx": "DOCX",
    "ecs": "ECS",
    "eks": "EKS",
    "gpu": "GPU",
    "hvac": "HVAC",
    "iac": "IaC",
    "llm": "LLM",
    "llms": "LLMs",
    "mcp": "MCP",
    "md": "MD",
    "mmo": "MMO",
    "oauth": "OAuth",
    "obj": "OBJ",
    "olap": "OLAP",
    "pdf": "PDF",
    "pptx": "PPTX",
    "pr": "PR",
    "qa": "QA",
    "r3f": "R3F",
    "saas": "SaaS",
    "sast": "SAST",
    "sdk": "SDK",
    "seo": "SEO",
    "sql": "SQL",
    "sre": "SRE",
    "svg": "SVG",
    "threejs": "Three.js",
    "ui": "UI",
    "ux": "UX",
    "vllm": "vLLM",
    "webgl": "WebGL",
    "webmcp": "WebMCP",
    "xlsx": "XLSX",
}


def title_case(slug: str) -> str:
    words = slug.split("-")
    capitalized = [ACRONYMS.get(w.lower(), w.capitalize()) for w in words]
    return " ".join(capitalized)


def clean_description(desc: str) -> str:
    desc = desc.strip().strip('"').strip("'").replace('"', "'")
    # Strip trailing negative-trigger contrast clause ("; not ...")
    desc = re.split(r";\s*(?:not|don't use|do not use)\b", desc, maxsplit=1, flags=re.IGNORECASE)[0].strip()
    # If description starts with "Use when "/"Use for ", strip only the leading prefix.
    m_lead = re.match(r"^(?:use when|use for)\s+(.+)$", desc, flags=re.IGNORECASE)
    if m_lead:
        desc = m_lead.group(1).strip()
        if desc:
            desc = desc[0].upper() + desc[1:]
    else:
        for trigger in ("Use when", "Use for", "use when", "use for"):
            if trigger in desc:
                desc = desc.split(trigger, 1)[0].strip()
                break
    if desc.endswith((".", ",", ";", ":")):
        desc = desc[:-1].strip()
    if len(desc) > 80:
        cut = desc[:77]
        cut = cut.rsplit(" ", 1)[0] if " " in cut else cut
        desc = cut.rstrip(" ,;:-(") + "..."
    return desc or "Execute specialized engineering skill"


FALLBACK_SHORT_DESC = "Execute specialized engineering skill"
_QUOTED_FIELD_RE = {
    field: re.compile(rf'^\s+{field}:\s*"([^"]+)"\s*$', re.MULTILINE)
    for field in ("display_name", "short_description", "default_prompt")
}


def validate_descriptor(openai_yaml: Path, expected_name: str) -> str | None:
    """Validate an agents/openai.yaml descriptor; return error reason or None."""
    try:
        text = openai_yaml.read_text(encoding="utf-8")
    except OSError as exc:
        return f"unreadable: {exc}"
    values: dict[str, str] = {}
    for field, pat in _QUOTED_FIELD_RE.items():
        match = pat.search(text)
        if not match or not match.group(1).strip():
            return f"missing or empty {field}"
        values[field] = match.group(1).strip()
    if values["short_description"] == FALLBACK_SHORT_DESC:
        return "uses fallback short_description"
    if f"${expected_name}" not in values["default_prompt"]:
        return f"default_prompt missing ${expected_name}"
    return None


def main() -> int:
    parser = argparse.ArgumentParser(description="Generate OpenAI Codex descriptors for core and overlay skills.")
    parser.add_argument("--check", action="store_true", help="Check for missing descriptors without writing.")
    parser.add_argument("--all", action="store_true", help="Overwrite existing descriptors.")
    args = parser.parse_args()

    skill_files = collect_skill_files()
    missing: list[Path] = []
    invalid: list[tuple[Path, str]] = []
    generated = 0
    updated = 0

    for skill_md in skill_files:
        skill_dir = skill_md.parent
        openai_yaml = skill_dir / "agents" / "openai.yaml"
        existed = openai_yaml.is_file()
        if not existed:
            missing.append(skill_dir)

        if args.check:
            if existed:
                meta, _, _ = parse_frontmatter(skill_md.read_text(encoding="utf-8"))
                expected_name = str(meta.get("name") or skill_dir.name)
                err = validate_descriptor(openai_yaml, expected_name)
                if err:
                    invalid.append((skill_dir, err))
            continue

        if existed and not args.all:
            continue

        meta, _, _ = parse_frontmatter(skill_md.read_text(encoding="utf-8"))
        name = str(meta.get("name") or skill_dir.name)
        raw_desc = str(meta.get("description") or "")
        disp_name = title_case(name)
        short_desc = clean_description(raw_desc)
        prompt = f"Use ${name} to execute {disp_name.lower()} tasks in this codebase."

        content = (
            "interface:\n"
            f'  display_name: "{disp_name}"\n'
            f'  short_description: "{short_desc}"\n'
            f'  default_prompt: "{prompt}"\n'
        )

        (skill_dir / "agents").mkdir(parents=True, exist_ok=True)
        openai_yaml.write_text(content, encoding="utf-8", newline="\n")
        if existed:
            updated += 1
        else:
            generated += 1

    if args.check:
        if missing or invalid:
            if missing:
                print(f"Missing agents/openai.yaml in {len(missing)}/{len(skill_files)} skills:")
                for m in missing:
                    print(f"  - {m.relative_to(ROOT)}")
            if invalid:
                print(f"Invalid agents/openai.yaml in {len(invalid)}/{len(skill_files)} skills:")
                for p, reason in invalid:
                    print(f"  - {p.relative_to(ROOT)}: {reason}")
            return 1
        print(f"All {len(skill_files)} skills have valid agents/openai.yaml descriptors.")
        return 0

    print(f"Codex descriptors updated: {generated} generated, {updated} overwritten across {len(skill_files)} skills.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
