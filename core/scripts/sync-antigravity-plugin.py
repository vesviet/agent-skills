#!/usr/bin/env python3
"""Synchronize the live agent-skills pack into Antigravity's installed plugin directory.

Mirrors:
- `plugin.json` metadata updated to current `VERSION` and live catalog counts
- All 40 roles (`core/roles/*.md`) into `<target>/agents/<role>.md` with YAML frontmatter
- All 199 skills (`core/skills/*/*/` + `overlays/*/skills/*/`) into `<target>/skills/<skill>/`

Supports `--check` to verify zero SHA-256 content drift (CRLF-normalized) across all skills and agents.
"""

from __future__ import annotations

import argparse
import ctypes
import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import stat
import sys
import tempfile

REPO_ROOT = Path(__file__).resolve().parent.parent.parent
CORE_DIR = REPO_ROOT / "core"
DEFAULT_PLUGIN_DIR = Path.home() / ".gemini" / "config" / "plugins" / "agent-skills"
SKIP_ROLE_FILES = {"README.md", "role-standard.md", "INDEX.md"}


def _sha256_norm(path: Path) -> str:
    data = path.read_bytes()
    if path.suffix.lower() in {".md", ".py", ".json", ".yaml", ".yml", ".txt", ".tsv"}:
        data = data.replace(b"\r\n", b"\n")
    return hashlib.sha256(data).hexdigest()


def collect_repo_roles() -> list[Path]:
    return sorted(p for p in (CORE_DIR / "roles").glob("*.md") if p.name not in SKIP_ROLE_FILES)


def collect_repo_skills() -> dict[str, Path]:
    skills: dict[str, Path] = {}
    for sm in sorted((CORE_DIR / "skills").glob("*/*/SKILL.md")):
        skills[sm.parent.name] = sm.parent
    for sm in sorted(REPO_ROOT.glob("overlays/*/skills/*/SKILL.md")):
        skills[sm.parent.name] = sm.parent
    return skills


def render_agent_markdown(role_path: Path) -> str:
    body = role_path.read_text(encoding="utf-8").replace("\r\n", "\n")
    role_name = role_path.stem
    mission_m = re.search(r"(?m)^Mission:\s*(.+)$", body)
    desc = mission_m.group(1).strip() if mission_m else f"Principal {role_name} role."
    if len(desc) > 132:
        desc = desc[:129].rstrip() + "..."
    role_standard = str(CORE_DIR / "roles" / "role-standard.md")
    return (
        f"---\n"
        f"name: {role_name}\n"
        f"description: >-\n"
        f"  {desc}\n"
        f"---\n\n"
        f"> **Role Standard Reference**: Always read and follow `{role_standard}` alongside this role definition.\n\n"
        f"{body.lstrip()}"
    )


def expected_plugin_description(version: str, roles_cnt: int, skills_cnt: int) -> str:
    wf_cnt = len([p for p in (CORE_DIR / "workflows").glob("*.md") if p.name not in SKIP_ROLE_FILES])
    sch_cnt = len(list((CORE_DIR / "contracts" / "schemas").glob("*.json")))
    return (
        f"Global Agent-Skills Engineering Pack v{version} "
        f"({roles_cnt} Roles, {skills_cnt} Skills, {wf_cnt} Workflows, {sch_cnt} Contracts, A2A 1.0 & Multi-Agent Swarm)."
    )


def _write_text_atomic(path: Path, content: str) -> None:
    """Write UTF-8 LF text atomically via sibling temp file to handle Windows Hidden files."""
    tmp_path: Path | None = None
    try:
        with tempfile.NamedTemporaryFile(
            mode="w",
            encoding="utf-8",
            newline="\n",
            dir=path.parent,
            prefix=f".{path.name}.",
            suffix=".tmp",
            delete=False,
        ) as handle:
            tmp_path = Path(handle.name)
            handle.write(content)
        os.replace(tmp_path, path)
    except BaseException:
        if tmp_path is not None and tmp_path.exists():
            tmp_path.unlink(missing_ok=True)
        raise


def _handle_remove_readonly(func, path: str, _exc) -> None:
    os.chmod(path, stat.S_IWRITE)
    func(path)


def _remove_tree(path: Path) -> None:
    """Remove directory tree cleanly even when Windows ReadOnly attributes are set."""
    if sys.version_info >= (3, 12):
        shutil.rmtree(path, onexc=_handle_remove_readonly)
    else:
        shutil.rmtree(path, onerror=_handle_remove_readonly)


def _iter_skill_files(skill_dir: Path) -> list[Path]:
    out: list[Path] = []
    for p in sorted(skill_dir.rglob("*")):
        if not p.is_file():
            continue
        if "__pycache__" in p.parts or p.suffix == ".pyc":
            continue
        out.append(p)
    return out


def sync_plugin(target_dir: Path) -> dict[str, int]:
    version = (REPO_ROOT / "VERSION").read_text(encoding="utf-8").strip()
    roles = collect_repo_roles()
    skills = collect_repo_skills()

    target_dir.mkdir(parents=True, exist_ok=True)
    plugin_json_path = target_dir / "plugin.json"
    meta = json.loads(plugin_json_path.read_text(encoding="utf-8")) if plugin_json_path.is_file() else {
        "name": "agent-skills",
        "logo": "assets/logo.svg",
        "disabled": False,
        "author": {"name": "vesviet"},
    }
    meta["description"] = expected_plugin_description(version, len(roles), len(skills))
    _write_text_atomic(plugin_json_path, json.dumps(meta, indent=2) + "\n")

    agents_dir = target_dir / "agents"
    agents_dir.mkdir(parents=True, exist_ok=True)
    desired_agent_names = {r.name for r in roles}
    for old in list(agents_dir.glob("*.md")):
        if old.name not in desired_agent_names:
            old.unlink()
    for role_path in roles:
        _write_text_atomic(agents_dir / role_path.name, render_agent_markdown(role_path))

    skills_dir = target_dir / "skills"
    skills_dir.mkdir(parents=True, exist_ok=True)
    for old_dir in list(skills_dir.iterdir()):
        if old_dir.is_dir() and old_dir.name not in skills:
            _remove_tree(old_dir)
    for sname, src_dir in skills.items():
        dst_dir = skills_dir / sname
        if dst_dir.exists():
            _remove_tree(dst_dir)
        shutil.copytree(src_dir, dst_dir, ignore=shutil.ignore_patterns("__pycache__", "*.pyc"))

    return {"version": version, "roles": len(roles), "skills": len(skills)}


def check_plugin(target_dir: Path) -> list[str]:
    errors: list[str] = []
    if not target_dir.is_dir():
        return [f"plugin directory missing: {target_dir}"]

    version = (REPO_ROOT / "VERSION").read_text(encoding="utf-8").strip()
    roles = collect_repo_roles()
    skills = collect_repo_skills()

    pjson = target_dir / "plugin.json"
    if not pjson.is_file():
        errors.append("missing plugin.json")
    else:
        meta = json.loads(pjson.read_text(encoding="utf-8"))
        exp_desc = expected_plugin_description(version, len(roles), len(skills))
        if meta.get("description") != exp_desc:
            errors.append(f"plugin.json description drift: got {meta.get('description')!r}, expected {exp_desc!r}")

    agents_dir = target_dir / "agents"
    installed_agents = {p.name for p in agents_dir.glob("*.md")} if agents_dir.is_dir() else set()
    desired_agents = {r.name for r in roles}
    if installed_agents != desired_agents:
        errors.append(
            f"agents mismatch: missing={sorted(desired_agents - installed_agents)}, extra={sorted(installed_agents - desired_agents)}"
        )

    skills_dir = target_dir / "skills"
    installed_skills = {p.parent.name for p in skills_dir.glob("*/SKILL.md")} if skills_dir.is_dir() else set()
    if installed_skills != set(skills.keys()):
        errors.append(
            f"skills mismatch: missing={sorted(set(skills.keys()) - installed_skills)}, extra={sorted(installed_skills - set(skills.keys()))}"
        )

    for sname, src_dir in skills.items():
        dst_dir = skills_dir / sname
        if not dst_dir.is_dir():
            continue
        src_files = {p.relative_to(src_dir).as_posix(): p for p in _iter_skill_files(src_dir)}
        dst_files = {p.relative_to(dst_dir).as_posix(): p for p in _iter_skill_files(dst_dir)}
        if set(src_files.keys()) != set(dst_files.keys()):
            errors.append(f"skill '{sname}': file list drift")
            continue
        for rel, spath in src_files.items():
            if _sha256_norm(spath) != _sha256_norm(dst_files[rel]):
                errors.append(f"skill '{sname}/{rel}': SHA-256 drift")

    return errors


def run_self_test() -> int:
    with tempfile.TemporaryDirectory() as tmp:
        target = Path(tmp) / "agent-skills"
        summary = sync_plugin(target)
        errs = check_plugin(target)
        assert errs == [], f"unexpected sync drift in self-test: {errs}"
        if os.name == "nt":
            file_attribute_hidden = 0x02
            ctypes.windll.kernel32.SetFileAttributesW(str(target / "plugin.json"), file_attribute_hidden)
            sample_agent = next((target / "agents").glob("*.md"), None)
            if sample_agent is not None:
                ctypes.windll.kernel32.SetFileAttributesW(str(sample_agent), file_attribute_hidden)
            sample_skill_md = next((target / "skills").glob("*/SKILL.md"), None)
            if sample_skill_md is not None:
                ctypes.windll.kernel32.SetFileAttributesW(str(sample_skill_md), file_attribute_hidden)
            summary = sync_plugin(target)
            errs = check_plugin(target)
            assert errs == [], f"unexpected sync drift over Windows Hidden files: {errs}"
    print(
        f"sync-antigravity-plugin.py --self-test PASSED "
        f"(v{summary['version']}, {summary['roles']} agents, {summary['skills']} skills, 0 SHA-256 drift)."
    )
    return 0


def main() -> int:
    parser = argparse.ArgumentParser(description="Sync agent-skills pack into Antigravity's installed plugin folder.")
    parser.add_argument("--target", type=Path, default=DEFAULT_PLUGIN_DIR)
    parser.add_argument("--check", action="store_true", help="Verify installed plugin matches live repo with 0 drift.")
    parser.add_argument("--self-test", action="store_true", help="Verify sync and drift check in a temporary directory.")
    args = parser.parse_args()

    if args.self_test:
        return run_self_test()

    if args.check:
        errs = check_plugin(args.target)
        if errs:
            print("Antigravity plugin sync check failed:")
            for err in errs[:20]:
                print(f"- {err}")
            if len(errs) > 20:
                print(f"- ... and {len(errs) - 20} more errors")
            return 1
        version = (REPO_ROOT / "VERSION").read_text(encoding="utf-8").strip()
        print(
            f"Antigravity plugin sync check PASSED: v{version} "
            f"({len(collect_repo_roles())} agents, {len(collect_repo_skills())} skills, 0 SHA-256 drift)."
        )
        return 0

    summary = sync_plugin(args.target)
    print(
        f"Synced Antigravity plugin at {args.target}: "
        f"v{summary['version']} ({summary['roles']} agents, {summary['skills']} skills)."
    )
    return 0


if __name__ == "__main__":
    sys.exit(main())
