#!/usr/bin/env python3
"""Per-repo harness profile scoping and preset resolver for agent-skills."""

from __future__ import annotations

import argparse
import json
import sys
import tempfile
from pathlib import Path
from typing import Any

try:
    import yaml  # type: ignore
except ImportError:
    yaml = None  # type: ignore


REQUIRED_PRESETS = (
    "review",
    "security-audit",
    "debug",
    "backend-api",
    "frontend-ui",
    "architect",
    "full",
    "core-10",
    "frontier-minimal",
)
VALID_HOOK_PROFILES = {"minimal", "standard", "strict"}
VALID_TARGETS = {"antigravity", "claude", "cursor", "codex", "zcode", "generic"}
VALID_CONFIG_KEYS = {
    "preset",
    "profile",
    "roles",
    "skills",
    "taxonomies",
    "exclude_skills",
    "hook_profile",
    "target",
}


class ScopeError(Exception):
    """Domain validation error (fail closed, exit 1)."""


class YamlParseError(Exception):
    """YAML syntax/parse error (exit 2)."""


def default_repo_root() -> Path:
    return Path(__file__).resolve().parents[2]


def _strip_inline_comment(line: str) -> str:
    """Strip inline # comments outside single or double quotes."""
    in_single = False
    in_double = False
    escape = False
    for idx, ch in enumerate(line):
        if escape:
            escape = False
            continue
        if ch == "\\" and in_double:
            escape = True
            continue
        if ch == "'" and not in_double:
            in_single = not in_single
        elif ch == '"' and not in_single:
            in_double = not in_double
        elif ch == "#" and not in_single and not in_double:
            if idx == 0 or line[idx - 1].isspace():
                return line[:idx].rstrip()
    return line.rstrip()


def _parse_scalar(raw: str) -> Any:
    val = raw.strip()
    if not val:
        return ""
    if val.startswith('"'):
        if len(val) < 2 or not val.endswith('"'):
            raise YamlParseError(f"Unterminated quote in scalar: {raw!r}")
        try:
            parsed = json.loads(val)
        except Exception as exc:
            raise YamlParseError(f"Invalid double-quoted scalar: {raw!r}") from exc
        if not isinstance(parsed, str):
            raise YamlParseError(f"Invalid double-quoted scalar: {raw!r}")
        return parsed
    if val.startswith("'"):
        if len(val) < 2 or not val.endswith("'"):
            raise YamlParseError(f"Unterminated quote in scalar: {raw!r}")
        inner = val[1:-1]
        if "'" in inner.replace("''", ""):
            raise YamlParseError(f"Invalid single-quoted scalar: {raw!r}")
        return inner.replace("''", "'")
    low = val.lower()
    if low in ("null", "~"):
        return None
    if low == "true":
        return True
    if low == "false":
        return False
    if val == "{}":
        return {}
    return val


def _split_flow_list(raw: str) -> list[Any]:
    inner = raw[1:-1].strip()
    if not inner:
        return []
    items: list[Any] = []
    buf: list[str] = []
    in_single = False
    in_double = False
    escape = False
    i = 0
    n = len(inner)
    while i < n:
        ch = inner[i]
        if escape:
            buf.append(ch)
            escape = False
            i += 1
            continue
        if ch == "\\" and in_double:
            buf.append(ch)
            escape = True
            i += 1
            continue
        if ch == "'" and not in_double:
            if in_single and i + 1 < n and inner[i + 1] == "'":
                buf.append("''")
                i += 2
                continue
            if not in_single and "".join(buf).strip():
                raise YamlParseError(f"Unexpected quote in flow list: {raw!r}")
            in_single = not in_single
            buf.append(ch)
        elif ch == '"' and not in_single:
            if not in_double and "".join(buf).strip():
                raise YamlParseError(f"Unexpected quote in flow list: {raw!r}")
            in_double = not in_double
            buf.append(ch)
        elif ch == "," and not in_single and not in_double:
            token = "".join(buf).strip()
            if not token:
                raise YamlParseError(f"Empty item in flow list: {raw!r}")
            items.append(_parse_scalar(token))
            buf = []
        elif ch in ("[", "]") and not in_single and not in_double:
            raise YamlParseError(f"Unexpected bracket '{ch}' in flow list: {raw!r}")
        else:
            buf.append(ch)
        i += 1
    if in_single or in_double:
        raise YamlParseError(f"Unterminated quote in flow list: {raw!r}")
    token = "".join(buf).strip()
    if token:
        items.append(_parse_scalar(token))
    return items


def _parse_value(raw: str) -> Any:
    val = raw.strip()
    if val.startswith("["):
        if not val.endswith("]"):
            raise YamlParseError(f"Unterminated flow list: {raw!r}")
        return _split_flow_list(val)
    return _parse_scalar(val)


def _bracket_delta(text: str) -> int:
    """Return net unquoted '[' minus ']' balance in a line."""
    delta = 0
    in_single = False
    in_double = False
    escape = False
    for ch in text:
        if escape:
            escape = False
            continue
        if ch == "\\" and in_double:
            escape = True
            continue
        if ch == "'" and not in_double:
            in_single = not in_single
        elif ch == '"' and not in_single:
            in_double = not in_double
        elif not in_single and not in_double:
            if ch == "[":
                delta += 1
            elif ch == "]":
                delta -= 1
    return delta


def _parse_yaml_minimal(text: str) -> dict[str, Any]:
    """Pure-stdlib YAML subset parser supporting mappings, block/flow lists, quotes, comments."""
    text = text.lstrip("\ufeff")
    tokens: list[tuple[int, str]] = []
    flow_indent = 0
    flow_parts: list[str] = []
    flow_depth = 0
    for lineno, raw_line in enumerate(text.splitlines(), start=1):
        if "\t" in raw_line[: len(raw_line) - len(raw_line.lstrip(" \t"))]:
            raise YamlParseError(f"Line {lineno}: tabs are not allowed in YAML indentation")
        cleaned = _strip_inline_comment(raw_line)
        stripped = cleaned.strip()
        if not stripped:
            continue
        indent = len(cleaned) - len(cleaned.lstrip(" "))
        if flow_depth == 0 and indent == 0 and stripped in ("---", "..."):
            continue
        if flow_depth > 0:
            flow_parts.append(stripped)
            flow_depth += _bracket_delta(stripped)
            if flow_depth < 0:
                raise YamlParseError(f"Line {lineno}: unexpected ']' in flow list")
            if flow_depth == 0:
                tokens.append((flow_indent, " ".join(flow_parts)))
                flow_parts = []
            continue
        delta = _bracket_delta(stripped)
        if delta > 0 and "[" in stripped:
            flow_indent = indent
            flow_parts = [stripped]
            flow_depth = delta
            continue
        if delta < 0:
            raise YamlParseError(f"Line {lineno}: unexpected ']'")
        tokens.append((indent, stripped))

    if flow_depth > 0:
        raise YamlParseError(f"Unterminated flow list: {' '.join(flow_parts)!r}")

    if not tokens:
        return {}

    def parse_node(index: int, expected_indent: int) -> tuple[Any, int]:
        if index >= len(tokens):
            return {}, index
        first_indent, first_content = tokens[index]
        is_list = first_content == "-" or first_content.startswith("- ")
        if is_list:
            arr: list[Any] = []
            while index < len(tokens):
                ind, content = tokens[index]
                if ind < expected_indent:
                    break
                if ind != expected_indent or not (content == "-" or content.startswith("- ")):
                    break
                item_raw = content[1:].strip() if content == "-" else content[2:].strip()
                index += 1
                if not item_raw:
                    if index < len(tokens) and tokens[index][0] > ind:
                        child, index = parse_node(index, tokens[index][0])
                        arr.append(child)
                    else:
                        arr.append(None)
                elif ":" in item_raw and not item_raw.startswith(('"', "'", "[")):
                    k, v = item_raw.split(":", 1)
                    k = k.strip()
                    v = v.strip()
                    entry: dict[str, Any] = {}
                    if v:
                        entry[k] = _parse_value(v)
                    elif index < len(tokens) and tokens[index][0] > ind:
                        child, index = parse_node(index, tokens[index][0])
                        entry[k] = child
                    else:
                        entry[k] = None
                    if index < len(tokens) and tokens[index][0] > ind:
                        extra, index = parse_node(index, tokens[index][0])
                        if isinstance(extra, dict):
                            entry.update(extra)
                    arr.append(entry)
                else:
                    arr.append(_parse_value(item_raw))
            return arr, index

        mapping: dict[str, Any] = {}
        while index < len(tokens):
            ind, content = tokens[index]
            if ind < expected_indent:
                break
            if ind > expected_indent:
                raise YamlParseError(f"Unexpected indentation at {content!r}")
            if content == "-" or content.startswith("- "):
                break
            if ":" not in content:
                raise YamlParseError(f"Invalid YAML mapping line: {content!r}")
            key, raw_val = content.split(":", 1)
            key = str(_parse_scalar(key.strip()))
            raw_val = raw_val.strip()
            index += 1
            if raw_val:
                mapping[key] = _parse_value(raw_val)
            elif index < len(tokens) and tokens[index][0] > ind:
                child, index = parse_node(index, tokens[index][0])
                mapping[key] = child
            else:
                mapping[key] = None
        return mapping, index

    parsed, next_idx = parse_node(0, tokens[0][0])
    if next_idx != len(tokens):
        raise YamlParseError(f"Unexpected trailing YAML content near {tokens[next_idx][1]!r}")
    if not isinstance(parsed, dict):
        raise YamlParseError("Top-level YAML config must be a mapping")
    return parsed


def load_yaml_config(path: Path, *, force_stdlib: bool = False) -> dict[str, Any]:
    try:
        text = path.read_text(encoding="utf-8")
    except (OSError, UnicodeDecodeError) as exc:
        raise YamlParseError(f"Failed to read YAML {path}: {exc}") from exc
    if yaml is not None and not force_stdlib:
        try:
            data = yaml.safe_load(text)
        except Exception as exc:
            raise YamlParseError(f"Failed to parse YAML {path}: {exc}") from exc
        if data is None:
            return {}
        if not isinstance(data, dict):
            raise YamlParseError(f"Top-level YAML in {path} must be a mapping")
        return {str(k): v for k, v in data.items()}
    return _parse_yaml_minimal(text)


def discover_catalog(repo_root: Path) -> dict[str, Any]:
    """Scan live roles, core/overlay skills, and core taxonomies from repo_root."""
    roles_dir = repo_root / "core" / "roles"
    roles: set[str] = set()
    if roles_dir.is_dir():
        for p in roles_dir.glob("*.md"):
            if p.name not in {"README.md", "role-standard.md", "INDEX.md"}:
                roles.add(p.stem)

    skills: dict[str, str] = {}
    taxonomies: dict[str, list[str]] = {}
    core_skills_dir = repo_root / "core" / "skills"
    if core_skills_dir.is_dir():
        for tax_dir in sorted(d for d in core_skills_dir.iterdir() if d.is_dir()):
            tax_name = tax_dir.name
            members: list[str] = []
            for skill_md in sorted(tax_dir.glob("*/SKILL.md")):
                skill_name = skill_md.parent.name
                skills[skill_name] = skill_md.relative_to(repo_root).as_posix()
                members.append(skill_name)
            taxonomies[tax_name] = members

    overlays_dir = repo_root / "overlays"
    if overlays_dir.is_dir():
        for skill_md in sorted(overlays_dir.glob("*/skills/*/SKILL.md")):
            skill_name = skill_md.parent.name
            skills[skill_name] = skill_md.relative_to(repo_root).as_posix()

    return {
        "roles": sorted(roles),
        "skills": dict(sorted(skills.items())),
        "taxonomies": dict(sorted(taxonomies.items())),
    }


def load_presets(presets_path: Path) -> dict[str, Any]:
    if not presets_path.is_file():
        raise ScopeError(f"Presets file not found: {presets_path}")
    try:
        raw = json.loads(presets_path.read_text(encoding="utf-8"))
    except Exception as exc:
        raise ScopeError(f"Invalid presets JSON {presets_path}: {exc}") from exc
    if not isinstance(raw, dict) or not isinstance(raw.get("presets"), dict):
        raise ScopeError(f"Presets file {presets_path} must contain top-level 'presets' object")
    return raw["presets"]


def _as_str_list(val: Any, field_name: str) -> list[str]:
    if val is None:
        return []
    if not isinstance(val, list) or not all(isinstance(x, str) for x in val):
        raise ScopeError(f"Config field '{field_name}' must be a list of strings")
    return [x.strip() for x in val if x.strip()]


def validate_catalog_entries(
    roles: list[str],
    skills: list[str],
    taxonomies: list[str],
    hook_profile: str | None,
    target: str | None,
    catalog: dict[str, Any],
    context: str,
    exclude_skills: list[str] | None = None,
) -> None:
    valid_roles = set(catalog["roles"])
    valid_skills = set(catalog["skills"].keys())
    valid_taxes = set(catalog["taxonomies"].keys())

    unknown_roles = sorted(set(roles) - valid_roles)
    if unknown_roles:
        raise ScopeError(f"{context}: unknown role(s): {', '.join(unknown_roles)}")
    unknown_skills = sorted(set(skills) - valid_skills)
    if unknown_skills:
        raise ScopeError(f"{context}: unknown skill(s): {', '.join(unknown_skills)}")
    if exclude_skills:
        unknown_excludes = sorted(set(exclude_skills) - valid_skills)
        if unknown_excludes:
            raise ScopeError(
                f"{context}: unknown skill(s) in exclude_skills: {', '.join(unknown_excludes)}"
            )
    unknown_taxes = sorted(set(taxonomies) - valid_taxes)
    if unknown_taxes:
        raise ScopeError(f"{context}: unknown taxonomy/taxonomies: {', '.join(unknown_taxes)}")
    if hook_profile is not None and hook_profile not in VALID_HOOK_PROFILES:
        raise ScopeError(
            f"{context}: invalid hook_profile '{hook_profile}'; expected one of {sorted(VALID_HOOK_PROFILES)}"
        )
    if target is not None and target not in VALID_TARGETS:
        raise ScopeError(
            f"{context}: invalid target '{target}'; expected one of {sorted(VALID_TARGETS)}"
        )


def resolve_scope(
    *,
    repo_root: Path,
    presets_path: Path,
    preset: str | None = None,
    config_path: Path | None = None,
    explicit_config: bool = False,
    expand_taxonomies: bool = False,
    force_stdlib_yaml: bool = False,
) -> dict[str, Any]:
    catalog = discover_catalog(repo_root)
    presets = load_presets(presets_path)

    cfg: dict[str, Any] = {}
    used_config_path: str | None = None
    if config_path is not None:
        if not config_path.is_file():
            if explicit_config:
                raise ScopeError(f"Config file not found: {config_path}")
        else:
            cfg = load_yaml_config(config_path, force_stdlib=force_stdlib_yaml)
            used_config_path = str(config_path)

    unknown_keys = sorted(set(cfg.keys()) - VALID_CONFIG_KEYS)
    if unknown_keys:
        raise ScopeError(
            f"Unknown config key(s) in {used_config_path}: {', '.join(unknown_keys)}. "
            f"Allowed: {', '.join(sorted(VALID_CONFIG_KEYS))}"
        )

    cfg_preset = cfg.get("preset")
    cfg_profile = cfg.get("profile")
    if cfg_preset is not None and not isinstance(cfg_preset, str):
        raise ScopeError("Config field 'preset' must be a string")
    if cfg_profile is not None and not isinstance(cfg_profile, str):
        raise ScopeError("Config field 'profile' must be a string")
    if cfg_preset and cfg_profile and cfg_preset != cfg_profile:
        raise ScopeError(
            f"Conflicting 'preset' ({cfg_preset!r}) and 'profile' ({cfg_profile!r}) in {used_config_path}"
        )

    effective_preset = preset or cfg_preset or cfg_profile
    if not effective_preset and not cfg:
        effective_preset = "full"

    base_roles: list[str] = []
    base_skills: list[str] = []
    base_taxes: list[str] = []
    base_hook = "standard"

    if effective_preset:
        if effective_preset not in presets:
            raise ScopeError(
                f"Unknown preset '{effective_preset}'. Available: {', '.join(sorted(presets.keys()))}"
            )
        pdata = presets[effective_preset]
        if not isinstance(pdata, dict):
            raise ScopeError(f"Preset '{effective_preset}' entry must be an object")
        base_roles = _as_str_list(pdata.get("roles"), f"presets.{effective_preset}.roles")
        base_skills = _as_str_list(pdata.get("skills"), f"presets.{effective_preset}.skills")
        base_taxes = _as_str_list(pdata.get("taxonomies"), f"presets.{effective_preset}.taxonomies")
        base_hook = pdata.get("hook_profile") or "standard"
        validate_catalog_entries(
            base_roles,
            base_skills,
            base_taxes,
            base_hook,
            None,
            catalog,
            f"preset '{effective_preset}'",
        )

    cfg_roles = _as_str_list(cfg.get("roles"), "roles")
    cfg_skills = _as_str_list(cfg.get("skills"), "skills")
    cfg_taxes = _as_str_list(cfg.get("taxonomies"), "taxonomies")
    cfg_excludes = _as_str_list(cfg.get("exclude_skills"), "exclude_skills")

    cfg_hook = cfg.get("hook_profile")
    if cfg_hook is not None and not isinstance(cfg_hook, str):
        raise ScopeError("Config field 'hook_profile' must be a string")
    cfg_target = cfg.get("target")
    if cfg_target is not None and not isinstance(cfg_target, str):
        raise ScopeError("Config field 'target' must be a string")

    validate_catalog_entries(
        cfg_roles,
        cfg_skills,
        cfg_taxes,
        cfg_hook,
        cfg_target,
        catalog,
        "config",
        exclude_skills=cfg_excludes,
    )

    roles = sorted(set(base_roles) | set(cfg_roles))
    taxes = sorted(set(base_taxes) | set(cfg_taxes))
    skills_set = set(base_skills) | set(cfg_skills)

    should_expand_taxes = expand_taxonomies or (
        bool(cfg_taxes) and not cfg_skills and not effective_preset
    )
    if should_expand_taxes:
        for tax in taxes:
            skills_set.update(catalog["taxonomies"].get(tax, []))

    exclude_set = set(cfg_excludes)
    removed_skills = sorted(skills_set & exclude_set)
    resolved_skills = sorted(skills_set - exclude_set)
    hook_profile = cfg_hook or base_hook

    skill_paths = {s: catalog["skills"][s] for s in resolved_skills}
    total_skills = len(catalog["skills"])
    reduction_pct = round((1.0 - len(resolved_skills) / total_skills) * 100.0, 1) if total_skills else 0.0

    return {
        "schema_version": "1.0",
        "preset": effective_preset,
        "config_path": used_config_path,
        "roles": roles,
        "skills": resolved_skills,
        "taxonomies": taxes,
        "excluded_skills": removed_skills,
        "hook_profile": hook_profile,
        "target": cfg_target,
        "skill_paths": skill_paths,
        "counts": {
            "total_catalog_skills": total_skills,
            "total_catalog_roles": len(catalog["roles"]),
            "total_catalog_taxonomies": len(catalog["taxonomies"]),
            "scoped_skills": len(resolved_skills),
            "scoped_roles": len(roles),
            "scoped_taxonomies": len(taxes),
            "excluded_skills": len(removed_skills),
            "reduction_pct": reduction_pct,
        },
    }


def list_presets_payload(repo_root: Path, presets_path: Path) -> dict[str, Any]:
    catalog = discover_catalog(repo_root)
    presets = load_presets(presets_path)
    total_skills = len(catalog["skills"])
    items: list[dict[str, Any]] = []
    for name, pdata in presets.items():
        roles = _as_str_list(pdata.get("roles"), f"{name}.roles")
        skills = _as_str_list(pdata.get("skills"), f"{name}.skills")
        taxes = _as_str_list(pdata.get("taxonomies"), f"{name}.taxonomies")
        hook = pdata.get("hook_profile", "standard")
        validate_catalog_entries(roles, skills, taxes, hook, None, catalog, f"preset '{name}'")
        reduction = round((1.0 - len(skills) / total_skills) * 100.0, 1) if total_skills else 0.0
        items.append(
            {
                "name": name,
                "description": pdata.get("description", ""),
                "hook_profile": hook,
                "role_count": len(roles),
                "skill_count": len(skills),
                "taxonomy_count": len(taxes),
                "reduction_pct": reduction,
            }
        )
    return {"schema_version": "1.0", "total_catalog_skills": total_skills, "presets": items}


def run_self_test(repo_root: Path, presets_path: Path) -> int:
    catalog = discover_catalog(repo_root)
    presets = load_presets(presets_path)
    assert set(REQUIRED_PRESETS).issubset(presets.keys()), "Missing required preset(s)"
    assert len(catalog["roles"]) == 40, f"Expected 40 roles, got {len(catalog['roles'])}"
    assert len(catalog["skills"]) == 199, f"Expected 199 skills, got {len(catalog['skills'])}"
    assert len(catalog["taxonomies"]) == 22, f"Expected 22 taxonomies, got {len(catalog['taxonomies'])}"

    full_res = resolve_scope(repo_root=repo_root, presets_path=presets_path, preset="full")
    assert full_res["counts"]["scoped_roles"] == 40
    assert full_res["counts"]["scoped_skills"] == 199
    assert full_res["counts"]["scoped_taxonomies"] == 22
    assert full_res["counts"]["reduction_pct"] == 0.0

    for name in REQUIRED_PRESETS:
        res = resolve_scope(repo_root=repo_root, presets_path=presets_path, preset=name)
        assert res["counts"]["scoped_skills"] > 0

    with tempfile.TemporaryDirectory() as tmp:
        tmp_path = Path(tmp)
        cfg_file = tmp_path / ".agent-skills.yaml"
        cfg_file.write_text(
            "\n".join(
                [
                    "---",
                    "# Per-repo scoping config",
                    "profile: review # inline comment",
                    "target: 'claude'",
                    "hook_profile: strict",
                    "skills: [",
                    '  "write-tests",',
                    '  "review-code",',
                    "] # multiline flow list",
                    "roles:",
                    "  - backend-developer",
                    "exclude_skills:",
                    "  - design-review",
                    "taxonomies: []",
                    "...",
                ]
            ),
            encoding="utf-8",
        )
        # 1. Pure-stdlib YAML fallback verification
        parsed_stdlib = load_yaml_config(cfg_file, force_stdlib=True)
        assert parsed_stdlib["profile"] == "review"
        assert parsed_stdlib["skills"] == ["write-tests", "review-code"]
        assert parsed_stdlib["roles"] == ["backend-developer"]
        assert parsed_stdlib["taxonomies"] == []

        # 2. Precedence: --preset overrides config profile; exclude_skills removes skill
        res_cfg = resolve_scope(
            repo_root=repo_root,
            presets_path=presets_path,
            config_path=cfg_file,
            explicit_config=True,
            force_stdlib_yaml=True,
        )
        assert res_cfg["preset"] == "review"
        assert "write-tests" in res_cfg["skills"]
        assert "design-review" not in res_cfg["skills"]
        assert res_cfg["excluded_skills"] == ["design-review"]
        assert res_cfg["hook_profile"] == "strict"
        assert res_cfg["target"] == "claude"

        res_override = resolve_scope(
            repo_root=repo_root,
            presets_path=presets_path,
            preset="debug",
            config_path=cfg_file,
            explicit_config=True,
        )
        assert res_override["preset"] == "debug"
        assert "systematic-debugging" in res_override["skills"]

        # 3. Negative fail-closed tests
        for bad_kwargs in (
            {"preset": "unknown-preset"},
            {"config_path": tmp_path / "missing.yaml", "explicit_config": True},
        ):
            try:
                resolve_scope(repo_root=repo_root, presets_path=presets_path, **bad_kwargs)
                raise AssertionError(f"Expected ScopeError for {bad_kwargs}")
            except ScopeError:
                pass

        for bad_content in (
            "skills: [nonexistent-skill-xyz]\n",
            "presets: review\n",
            "exclude_skills: [nonexistent-skill-xyz]\n",
        ):
            bad_cfg = tmp_path / "bad.yaml"
            bad_cfg.write_text(bad_content, encoding="utf-8")
            try:
                resolve_scope(repo_root=repo_root, presets_path=presets_path, config_path=bad_cfg, explicit_config=True)
                raise AssertionError(f"Expected ScopeError for {bad_content!r}")
            except ScopeError:
                pass

        non_utf8 = tmp_path / "non_utf8.yaml"
        non_utf8.write_bytes(b"\xff\xfe\x00\x00preset: debug\n")
        try:
            load_yaml_config(non_utf8)
            raise AssertionError("Expected YamlParseError for non-UTF-8 file")
        except YamlParseError:
            pass

    print("profile-scope.py --self-test PASSED (9 presets, live catalog, stdlib YAML, precedence, fail-closed).")
    return 0


def main() -> int:
    parser = argparse.ArgumentParser(description="Resolve per-repo agent-skills scoping profiles and presets.")
    parser.add_argument("--preset", default=None, help="Named preset (overrides .agent-skills.yaml preset/profile).")
    parser.add_argument("--config", default=None, help="Path to .agent-skills.yaml config file.")
    parser.add_argument("--list-presets", action="store_true", help="List available presets.")
    parser.add_argument("--resolve", action="store_true", help="Resolve effective scoped roles, skills, and paths.")
    parser.add_argument("--expand-taxonomies", action="store_true", help="Expand preset/config taxonomies into member skills.")
    parser.add_argument("--json", action="store_true", help="Emit JSON output.")
    parser.add_argument("--repo-root", default=None, help="Override repository root directory.")
    parser.add_argument("--presets-path", default=None, help="Override harness-presets.json path.")
    parser.add_argument("--self-test", action="store_true", help="Run built-in hermetic verification.")

    args = parser.parse_args()
    repo_root = Path(args.repo_root).resolve() if args.repo_root else default_repo_root()
    presets_path = (
        Path(args.presets_path).resolve()
        if args.presets_path
        else (repo_root / "core" / "policies" / "harness-presets.json")
    )

    try:
        if args.self_test:
            return run_self_test(repo_root, presets_path)

        if args.list_presets:
            payload = list_presets_payload(repo_root, presets_path)
            if args.json:
                print(json.dumps(payload, indent=2))
            else:
                print(f"Harness Presets (catalog: {payload['total_catalog_skills']} skills):")
                for p in payload["presets"]:
                    print(
                        f"  - {p['name']:15s} skills={p['skill_count']:3d} roles={p['role_count']:2d} "
                        f"hook={p['hook_profile']:8s} (-{p['reduction_pct']:4.1f}%) | {p['description']}"
                    )
            return 0

        explicit_cfg = args.config is not None
        if args.config is not None:
            cfg_path: Path | None = Path(args.config).resolve()
        else:
            cwd_cfg = Path.cwd() / ".agent-skills.yaml"
            cfg_path = cwd_cfg if cwd_cfg.is_file() else None

        if not args.resolve and not args.preset and cfg_path is None:
            parser.print_help(sys.stderr)
            return 2

        resolved = resolve_scope(
            repo_root=repo_root,
            presets_path=presets_path,
            preset=args.preset,
            config_path=cfg_path,
            explicit_config=explicit_cfg,
            expand_taxonomies=args.expand_taxonomies,
        )
        if args.json:
            print(json.dumps(resolved, indent=2))
        else:
            c = resolved["counts"]
            print(f"Preset: {resolved['preset'] or '(custom)'} | Hook profile: {resolved['hook_profile']}")
            if resolved["target"]:
                print(f"Target: {resolved['target']}")
            print(
                f"Scoped: {c['scoped_skills']}/{c['total_catalog_skills']} skills "
                f"(-{c['reduction_pct']}%), {c['scoped_roles']} roles, {c['scoped_taxonomies']} taxonomies"
            )
            print(f"Roles:  {', '.join(resolved['roles']) or '(none)'}")
            print(f"Skills: {', '.join(resolved['skills']) or '(none)'}")
        return 0
    except ScopeError as exc:
        if args.json:
            print(json.dumps({"ok": False, "error": str(exc)}))
        print(f"ERROR: {exc}", file=sys.stderr)
        return 1
    except YamlParseError as exc:
        if args.json:
            print(json.dumps({"ok": False, "error": str(exc)}))
        print(f"YAML PARSE ERROR: {exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
