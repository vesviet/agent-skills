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
import yaml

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


def _collect_core_skills() -> dict[str, Path]:
    return {sm.parent.name: sm.parent for sm in sorted((CORE_DIR / "skills").glob("*/*/SKILL.md"))}


def resolve_scoped_catalog(preset: str | None = None, pack: str | None = None) -> tuple[list[Path], dict[str, Path]]:
    """Resolve optional --preset or --pack filter to a subset of roles and skills."""
    all_roles = collect_repo_roles()
    all_skills = collect_repo_skills()
    if preset and pack:
        raise ValueError("Cannot combine --preset and --pack")

    if preset:
        presets_path = CORE_DIR / "policies" / "harness-presets.json"
        data = json.loads(presets_path.read_text(encoding="utf-8"))
        presets = data.get("presets", {})
        if preset not in presets:
            raise ValueError(f"Unknown preset '{preset}'. Available: {sorted(presets.keys())}")
        entry = presets[preset]
        skill_names = entry.get("skills", [])
        role_names = set(entry.get("roles", []))
        if "*" in skill_names:
            sel_skills = all_skills
        else:
            sel_skills = {k: all_skills[k] for k in skill_names if k in all_skills}
        sel_roles = [r for r in all_roles if not role_names or r.stem in role_names]
        return sel_roles, sel_skills

    if pack:
        if not re.fullmatch(r"[a-z0-9-]+", pack):
            raise ValueError(f"Invalid pack slug '{pack}': must match [a-z0-9-]+")
        packs_dir = (REPO_ROOT / "packs").resolve()
        manifest_path = (packs_dir / pack / "manifest.yaml").resolve()
        if not manifest_path.is_relative_to(packs_dir):
            raise ValueError(f"Invalid pack path traversal: '{pack}'")
        if not manifest_path.is_file():
            avail = sorted(p.parent.name for p in (REPO_ROOT / "packs").glob("*/manifest.yaml"))
            raise ValueError(f"Unknown pack '{pack}'. Available: {avail}")
        manifest = yaml.safe_load(manifest_path.read_text(encoding="utf-8")) or {}
        includes = manifest.get("includes", []) or []
        sel_skills: dict[str, Path] = {}
        if "core" in includes:
            sel_skills.update(_collect_core_skills())
        for inc in includes:
            if isinstance(inc, str) and inc.startswith("overlays/"):
                ov_dir = REPO_ROOT / inc / "skills"
                if ov_dir.is_dir():
                    for sm in sorted(ov_dir.glob("*/SKILL.md")):
                        sel_skills[sm.parent.name] = sm.parent
        sel_roles = all_roles
        return sel_roles, sel_skills

    return all_roles, all_skills


def estimate_customization_tokens(roles: list[Path], skills: dict[str, Path], target_dir: Path) -> int:
    """Estimate Antigravity 20k shared customization budget footprint in tokens (~4 chars/tok)."""
    total_chars = 0
    for rpath in roles:
        body = rpath.read_text(encoding="utf-8").replace("\r\n", "\n")
        mission_m = re.search(r"(?m)^Mission:\s*(.+)$", body)
        desc = mission_m.group(1).strip() if mission_m else f"Principal {rpath.stem} role."
        if len(desc) > 132:
            desc = desc[:129].rstrip() + "..."
        total_chars += len(f"- {rpath.stem}: {desc}\n")
    for sname, sdir in skills.items():
        text = (sdir / "SKILL.md").read_text(encoding="utf-8", errors="replace")
        sdesc = ""
        if text.startswith("---"):
            parts = text.split("---", 2)
            if len(parts) >= 3:
                meta = yaml.safe_load(parts[1]) or {}
                if isinstance(meta, dict):
                    sdesc = str(meta.get("description") or "")
        spath = target_dir / "skills" / sname / "SKILL.md"
        total_chars += len(f"- {sname} ({spath}): {sdesc}\n")
    return total_chars // 4


def export_workspace_agents(workspace_dir: Path, skills: dict[str, Path], prune: bool = False) -> dict[str, int | str]:
    """Export flattened <workspace>/.agents/skills/<skill>/ bundles for Antigravity Remote Agents."""
    skills_dir = workspace_dir / ".agents" / "skills"
    skills_dir.mkdir(parents=True, exist_ok=True)
    if prune:
        for old_dir in list(skills_dir.iterdir()):
            if old_dir.is_dir() and old_dir.name not in skills:
                _remove_tree(old_dir)
    for sname, src_dir in skills.items():
        dst_dir = skills_dir / sname
        if dst_dir.exists():
            _remove_tree(dst_dir)
        shutil.copytree(src_dir, dst_dir, ignore=shutil.ignore_patterns("__pycache__", "*.pyc"))
    return {"skills": len(skills), "target": str(skills_dir)}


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


def sync_plugin(target_dir: Path, preset: str | None = None, pack: str | None = None) -> dict[str, int | str]:
    version = (REPO_ROOT / "VERSION").read_text(encoding="utf-8").strip()
    roles, skills = resolve_scoped_catalog(preset=preset, pack=pack)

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

    est_tokens = estimate_customization_tokens(roles, skills, target_dir)
    return {"version": version, "roles": len(roles), "skills": len(skills), "est_tokens": est_tokens}


def check_plugin(target_dir: Path, preset: str | None = None, pack: str | None = None) -> list[str]:
    errors: list[str] = []
    if not target_dir.is_dir():
        return [f"plugin directory missing: {target_dir}"]

    version = (REPO_ROOT / "VERSION").read_text(encoding="utf-8").strip()
    roles, skills = resolve_scoped_catalog(preset=preset, pack=pack)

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
        preset_target = Path(tmp) / "preset-core10"
        p_sum = sync_plugin(preset_target, preset="core-10")
        assert p_sum["skills"] == 10 and p_sum["est_tokens"] < 2500, p_sum
        assert check_plugin(preset_target, preset="core-10") == []
        pack_target = Path(tmp) / "pack-obj"
        k_sum = sync_plugin(pack_target, pack="obj-team")
        assert (pack_target / "skills" / "develop-obj-feature" / "SKILL.md").is_file()
        assert not (pack_target / "skills" / "develop-b2b-golf-feature").exists()
        assert check_plugin(pack_target, pack="obj-team") == []
        ws_dir = Path(tmp) / "workspace"
        custom_skill = ws_dir / ".agents" / "skills" / "my-custom-skill"
        custom_skill.mkdir(parents=True)
        (custom_skill / "SKILL.md").write_text("---\nname: my-custom-skill\n---\n", encoding="utf-8")
        _, core10_skills = resolve_scoped_catalog(preset="core-10")
        ws_sum = export_workspace_agents(ws_dir, core10_skills)
        assert ws_sum["skills"] == 10 and (ws_dir / ".agents" / "skills" / "review-code" / "SKILL.md").is_file()
        assert (custom_skill / "SKILL.md").is_file(), "default export must preserve custom workspace skills"
        export_workspace_agents(ws_dir, core10_skills, prune=True)
        assert not custom_skill.exists(), "prune=True must remove unmanaged workspace skills"
        for bad_pack in ("../etc", "nonexistent-pack"):
            try:
                resolve_scoped_catalog(pack=bad_pack)
                raise AssertionError(f"Expected ValueError for pack={bad_pack!r}")
            except ValueError:
                pass
    print(
        f"sync-antigravity-plugin.py --self-test PASSED "
        f"(v{summary['version']}, {summary['roles']} agents, {summary['skills']} skills, "
        f"~{summary['est_tokens']} tok, 0 SHA-256 drift)."
    )
    return 0


def main() -> int:
    parser = argparse.ArgumentParser(description="Sync agent-skills pack into Antigravity's installed plugin folder.")
    parser.add_argument("--target", type=Path, default=DEFAULT_PLUGIN_DIR)
    scope = parser.add_mutually_exclusive_group()
    scope.add_argument("--preset", type=str, default=None, help="Sync only a preset from harness-presets.json (e.g., core-10).")
    scope.add_argument("--pack", type=str, default=None, help="Sync only skills/overlays included in packs/<name>/manifest.yaml.")
    parser.add_argument("--export-workspace-agents", type=Path, default=None, help="Export flattened <dir>/.agents/skills/ for Remote Agents.")
    parser.add_argument("--prune", action="store_true", help="Remove unmanaged dirs inside <dir>/.agents/skills/ during workspace export.")
    parser.add_argument("--check", action="store_true", help="Verify installed plugin matches live repo with 0 drift.")
    parser.add_argument("--self-test", action="store_true", help="Verify sync and drift check in a temporary directory.")
    args = parser.parse_args()

    if args.self_test:
        return run_self_test()

    if args.export_workspace_agents is not None and args.check:
        parser.error("Cannot combine --export-workspace-agents with --check")
    if args.prune and args.export_workspace_agents is None:
        parser.error("--prune requires --export-workspace-agents")

    try:
        if args.export_workspace_agents is not None:
            _, sel_skills = resolve_scoped_catalog(preset=args.preset, pack=args.pack)
            ws = export_workspace_agents(args.export_workspace_agents, sel_skills, prune=args.prune)
            print(f"Exported {ws['skills']} workspace skills to {ws['target']}.")
            return 0

        if args.check:
            errs = check_plugin(args.target, preset=args.preset, pack=args.pack)
            if errs:
                print("Antigravity plugin sync check failed:")
                for err in errs[:20]:
                    print(f"- {err}")
                if len(errs) > 20:
                    print(f"- ... and {len(errs) - 20} more errors")
                return 1
            version = (REPO_ROOT / "VERSION").read_text(encoding="utf-8").strip()
            roles, skills = resolve_scoped_catalog(preset=args.preset, pack=args.pack)
            est_tok = estimate_customization_tokens(roles, skills, args.target)
            print(
                f"Antigravity plugin sync check PASSED: v{version} "
                f"({len(roles)} agents, {len(skills)} skills, ~{est_tok}/20000 tok, 0 SHA-256 drift)."
            )
            return 0

        summary = sync_plugin(args.target, preset=args.preset, pack=args.pack)
    except ValueError as exc:
        print(f"Error: {exc}", file=sys.stderr)
        return 2

    print(
        f"Synced Antigravity plugin at {args.target}: "
        f"v{summary['version']} ({summary['roles']} agents, {summary['skills']} skills, "
        f"~{summary['est_tokens']}/20000 tok)."
    )
    return 0


if __name__ == "__main__":
    sys.exit(main())
