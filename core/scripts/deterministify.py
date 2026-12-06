#!/usr/bin/env python3
"""Deterministify: convert normative markdown conventions and rule specs into deterministic checks."""

from __future__ import annotations

import argparse
import ast
import fnmatch
import hashlib
import json
import os
import re
import subprocess
import sys
import tempfile
from pathlib import Path
from typing import Any

DETERMINISTIC_KINDS = (
    "regex_ban",
    "file_invariant",
    "structured_field",
    "markdown_invariant",
)
ALL_KINDS = DETERMINISTIC_KINDS + ("advisory_manual",)
SKIP_DIRS = {".git", "__pycache__", "node_modules", ".pytest_cache", ".venv", "venv"}

NORMATIVE_TRIGGER_RE = re.compile(
    r"(?:\b(?:MUST\s+NOT|MUST|NEVER|ALWAYS|DO\s+NOT|PROHIBITED|FORBIDDEN|REQUIRED)\b|"
    r"BẮT\s+BUỘC|TUYỆT\s+ĐỐI\s+CẤM|^\[?CORRECTION\]?:)",
    re.IGNORECASE,
)


def _strip_quotes(s: str) -> str:
    s = s.strip()
    if len(s) >= 2 and ((s[0] == '"' and s[-1] == '"') or (s[0] == "'" and s[-1] == "'")):
        return s[1:-1]
    return s


def _strip_yaml_comment(line: str) -> str:
    in_s = False
    in_d = False
    for i, ch in enumerate(line):
        if ch == "'" and not in_d:
            in_s = not in_s
        elif ch == '"' and not in_s:
            in_d = not in_d
        elif ch == "#" and not in_s and not in_d:
            if i == 0 or line[i - 1].isspace():
                return line[:i].rstrip()
    return line.rstrip()


def _parse_yaml_scalar(raw: str) -> Any:
    val = raw.strip()
    if not val:
        return ""
    if (val.startswith('"') and val.endswith('"')) or (val.startswith("'") and val.endswith("'")):
        if val[0] == '"':
            try:
                return json.loads(val)
            except Exception:
                return val[1:-1]
        return val[1:-1]
    low = val.lower()
    if low in ("null", "~"):
        return None
    if low == "true":
        return True
    if low == "false":
        return False
    if re.fullmatch(r"-?\d+", val):
        return int(val)
    if re.fullmatch(r"-?\d+\.\d+", val):
        return float(val)
    if val == "{}":
        return {}
    return val


def _split_flow_list(raw: str) -> list[Any]:
    inner = raw[1:-1].strip()
    if not inner:
        return []
    items: list[Any] = []
    buf: list[str] = []
    in_s = False
    in_d = False
    for ch in inner:
        if ch == "'" and not in_d:
            in_s = not in_s
            buf.append(ch)
        elif ch == '"' and not in_s:
            in_d = not in_d
            buf.append(ch)
        elif ch == "," and not in_s and not in_d:
            tok = "".join(buf).strip()
            if tok:
                items.append(_parse_yaml_scalar(tok))
            buf = []
        else:
            buf.append(ch)
    tok = "".join(buf).strip()
    if tok:
        items.append(_parse_yaml_scalar(tok))
    return items


def _parse_yaml_value(raw: str) -> Any:
    val = raw.strip()
    if val.startswith("[") and val.endswith("]"):
        return _split_flow_list(val)
    return _parse_yaml_scalar(val)


def parse_yaml_stdlib(text: str) -> Any:
    """Pure-stdlib YAML subset parser supporting mappings, lists, scalars, and comments."""
    text = text.lstrip("\ufeff")
    tokens: list[tuple[int, str]] = []
    for raw_line in text.splitlines():
        cleaned = _strip_yaml_comment(raw_line)
        stripped = cleaned.strip()
        if not stripped:
            continue
        indent = len(cleaned) - len(cleaned.lstrip(" "))
        tokens.append((indent, stripped))
    if not tokens:
        return {}

    def parse_node(idx: int, expected_indent: int) -> tuple[Any, int]:
        if idx >= len(tokens):
            return {}, idx
        _, first = tokens[idx]
        if first == "-" or first.startswith("- "):
            arr: list[Any] = []
            while idx < len(tokens):
                ind, content = tokens[idx]
                if ind < expected_indent or ind != expected_indent:
                    break
                if not (content == "-" or content.startswith("- ")):
                    break
                item_raw = content[1:].strip() if content == "-" else content[2:].strip()
                idx += 1
                if not item_raw:
                    if idx < len(tokens) and tokens[idx][0] > ind:
                        child, idx = parse_node(idx, tokens[idx][0])
                        arr.append(child)
                    else:
                        arr.append(None)
                elif ":" in item_raw and not item_raw.startswith(('"', "'", "[")):
                    k, v = item_raw.split(":", 1)
                    entry: dict[str, Any] = {}
                    v = v.strip()
                    if v:
                        entry[k.strip()] = _parse_yaml_value(v)
                    elif idx < len(tokens) and tokens[idx][0] > ind:
                        child, idx = parse_node(idx, tokens[idx][0])
                        entry[k.strip()] = child
                    else:
                        entry[k.strip()] = None
                    if idx < len(tokens) and tokens[idx][0] > ind:
                        extra, idx = parse_node(idx, tokens[idx][0])
                        if isinstance(extra, dict):
                            entry.update(extra)
                    arr.append(entry)
                else:
                    arr.append(_parse_yaml_value(item_raw))
            return arr, idx

        mapping: dict[str, Any] = {}
        while idx < len(tokens):
            ind, content = tokens[idx]
            if ind < expected_indent or ind > expected_indent:
                break
            if content == "-" or content.startswith("- "):
                break
            if ":" not in content:
                idx += 1
                continue
            k, raw_v = content.split(":", 1)
            k = str(_parse_yaml_scalar(k.strip()))
            raw_v = raw_v.strip()
            idx += 1
            if raw_v:
                mapping[k] = _parse_yaml_value(raw_v)
            elif idx < len(tokens) and tokens[idx][0] > ind:
                child, idx = parse_node(idx, tokens[idx][0])
                mapping[k] = child
            else:
                mapping[k] = None
        return mapping, idx

    parsed, _ = parse_node(0, tokens[0][0])
    return parsed


def compute_rule_id(kind: str, spec: dict[str, Any]) -> str:
    canonical = json.dumps({"kind": kind, "spec": spec}, sort_keys=True, ensure_ascii=True)
    digest = hashlib.sha256(canonical.encode("utf-8")).hexdigest()[:8]
    return f"{kind}-{digest}"


def normalize_rule(raw: dict[str, Any], source: str) -> dict[str, Any]:
    if not isinstance(raw, dict):
        raise ValueError(f"Rule entry in {source} must be a mapping")
    raw_kind = raw.get("kind")
    kind = raw_kind.strip() if isinstance(raw_kind, str) else ""
    if kind not in ALL_KINDS:
        raise ValueError(f"Unknown rule kind {raw_kind!r} in {source}")
    spec = raw.get("spec")
    if not isinstance(spec, dict):
        raise ValueError(f"Rule {kind!r} in {source} requires a mapping 'spec'")

    norm_spec = dict(spec)
    if kind == "regex_ban":
        if "globs" in norm_spec and norm_spec["globs"] is not None:
            raw_globs = norm_spec["globs"]
            if not isinstance(raw_globs, list) or not all(isinstance(g, str) for g in raw_globs):
                raise ValueError(f"regex_ban 'globs' in {source} must be a list of strings")
            globs = list(raw_globs)
        elif "glob" in norm_spec and norm_spec["glob"] is not None:
            raw_glob = norm_spec.pop("glob")
            if not isinstance(raw_glob, str):
                raise ValueError(f"regex_ban 'glob' in {source} must be a string")
            globs = [raw_glob]
        else:
            globs = []

        raw_ex_globs = norm_spec.get("exclude_globs")
        if raw_ex_globs is None:
            ex_globs_list: list[str] = []
        elif isinstance(raw_ex_globs, list) and all(isinstance(g, str) for g in raw_ex_globs):
            ex_globs_list = list(raw_ex_globs)
        else:
            raise ValueError(f"regex_ban 'exclude_globs' in {source} must be a list of strings")

        raw_pattern = norm_spec.get("pattern", "")
        if not isinstance(raw_pattern, str):
            raise ValueError(f"regex_ban 'pattern' in {source} must be a string")

        norm_spec = {
            "globs": sorted(globs),
            "pattern": raw_pattern,
            "mode": str(norm_spec.get("mode", "forbid")),
            "flags": str(norm_spec.get("flags", "")),
            "exclude_globs": sorted(ex_globs_list),
        }
        rx_flags = (re.IGNORECASE if "i" in norm_spec["flags"] else 0) | (
            re.MULTILINE if "m" in norm_spec["flags"] else 0
        )
        try:
            re.compile(norm_spec["pattern"], rx_flags)
        except re.error as exc:
            raise ValueError(f"Invalid regex_ban pattern {norm_spec['pattern']!r} in {source}: {exc}") from exc
    elif kind == "file_invariant":
        raw_ex_names = norm_spec.get("exclude_names")
        if raw_ex_names is None:
            ex_names_list: list[str] = []
        elif isinstance(raw_ex_names, list) and all(isinstance(x, str) for x in raw_ex_names):
            ex_names_list = list(raw_ex_names)
        else:
            raise ValueError(f"file_invariant 'exclude_names' in {source} must be a list of strings")
        norm_spec = {
            "path": norm_spec.get("path"),
            "glob": norm_spec.get("glob"),
            "check": str(norm_spec.get("check", "exists")),
            "value": norm_spec.get("value"),
            "exclude_names": sorted(ex_names_list),
        }
    elif kind == "structured_field":
        norm_spec = {
            "glob": str(norm_spec.get("glob", "")),
            "format": str(norm_spec.get("format", "json")),
            "key_path": str(norm_spec.get("key_path", "")),
            "op": str(norm_spec.get("op", "exists")),
            "value": norm_spec.get("value"),
            "ref_file": norm_spec.get("ref_file"),
        }
        if norm_spec["op"] == "matches_regex":
            rx_pat = str(norm_spec.get("value") or "")
            try:
                re.compile(rx_pat)
            except re.error as exc:
                raise ValueError(f"Invalid matches_regex pattern {rx_pat!r} in {source}: {exc}") from exc
    elif kind == "markdown_invariant":
        raw_ex_names = norm_spec.get("exclude_names")
        if raw_ex_names is None:
            ex_names_list = []
        elif isinstance(raw_ex_names, list) and all(isinstance(x, str) for x in raw_ex_names):
            ex_names_list = list(raw_ex_names)
        else:
            raise ValueError(f"markdown_invariant 'exclude_names' in {source} must be a list of strings")
        norm_spec = {
            "glob": str(norm_spec.get("glob", "")),
            "check": str(norm_spec.get("check", "required_heading")),
            "value": str(norm_spec.get("value", "")),
            "exclude_names": sorted(ex_names_list),
        }
        if norm_spec["check"] == "required_regex":
            try:
                re.compile(norm_spec["value"])
            except re.error as exc:
                raise ValueError(f"Invalid required_regex pattern {norm_spec['value']!r} in {source}: {exc}") from exc
    elif kind == "advisory_manual":
        norm_spec = {
            "raw_text": str(norm_spec.get("raw_text", "")).strip(),
            "reason": str(norm_spec.get("reason", "no concrete target or verifiable predicate")),
        }

    statement = str(raw.get("statement") or raw.get("title") or norm_spec.get("raw_text") or kind).strip()
    severity = "advisory" if kind == "advisory_manual" else str(raw.get("severity", "error"))
    return {
        "rule_id": compute_rule_id(kind, norm_spec),
        "kind": kind,
        "severity": severity,
        "statement": statement,
        "spec": norm_spec,
        "sources": [source],
    }


def _strip_markdown_bold_outside_backticks(text: str) -> str:
    """Strip markdown ** bold markers only outside backtick code spans."""
    parts = re.split(r"(`[^`]*`)", text)
    return "".join(
        part if (len(part) >= 2 and part.startswith("`") and part.endswith("`")) else part.replace("**", "")
        for part in parts
    )


def _classify_markdown_line(line: str, source: str) -> dict[str, Any]:
    clean = re.sub(r"^\s*(?:[-*+]|\d+\.|>)\s*", "", line).strip()
    clean_no_bold = _strip_markdown_bold_outside_backticks(clean)

    # 1. File existence / non-existence
    m_exist = re.search(r"`([^`]+)`\s+(?:MUST|ALWAYS)\s+exist\b", clean_no_bold, re.IGNORECASE)
    if m_exist:
        return normalize_rule(
            {
                "kind": "file_invariant",
                "statement": clean,
                "spec": {"path": m_exist.group(1), "glob": None, "check": "exists", "value": None},
            },
            source,
        )  # type: ignore[return-value]

    m_not_exist = re.search(
        r"(?:MUST\s+NOT\s+exist|NEVER\s+create|Zero)\s+`([^`]+)`(?:\s+(?:files\s+)?in\s+`([^`]+)`)?",
        clean_no_bold,
        re.IGNORECASE,
    )
    if m_not_exist:
        target = m_not_exist.group(1)
        directory = m_not_exist.group(2)
        if directory:
            glob_pat = f"{directory.rstrip('/')}/{target.lstrip('/')}"
            return normalize_rule(
                {
                    "kind": "file_invariant",
                    "statement": clean,
                    "spec": {"path": None, "glob": glob_pat, "check": "exact_count", "value": 0},
                },
                source,
            )  # type: ignore[return-value]
        if "*" in target:
            return normalize_rule(
                {
                    "kind": "file_invariant",
                    "statement": clean,
                    "spec": {"path": None, "glob": target, "check": "exact_count", "value": 0},
                },
                source,
            )  # type: ignore[return-value]
        return normalize_rule(
            {
                "kind": "file_invariant",
                "statement": clean,
                "spec": {"path": target, "glob": None, "check": "not_exists", "value": None},
            },
            source,
        )  # type: ignore[return-value]

    # 2. Exact / max file count or max lines
    m_exact_cnt = re.search(
        r"`([^`]+)`\s+MUST\s+have\s+exact\s+count\s+(\d+)", clean_no_bold, re.IGNORECASE
    )
    if m_exact_cnt:
        return normalize_rule(
            {
                "kind": "file_invariant",
                "statement": clean,
                "spec": {
                    "path": None,
                    "glob": m_exact_cnt.group(1),
                    "check": "exact_count",
                    "value": int(m_exact_cnt.group(2)),
                },
            },
            source,
        )  # type: ignore[return-value]

    m_max_cnt = re.search(
        r"(?:<=|at\s+most)\s*(\d+)\s+files?\s+in\s+`([^`]+)`", clean_no_bold, re.IGNORECASE
    )
    if m_max_cnt:
        d = m_max_cnt.group(2).rstrip("/")
        return normalize_rule(
            {
                "kind": "file_invariant",
                "statement": clean,
                "spec": {
                    "path": None,
                    "glob": f"{d}/*" if "*" not in d else d,
                    "check": "max_count",
                    "value": int(m_max_cnt.group(1)),
                },
            },
            source,
        )  # type: ignore[return-value]

    m_max_lines = re.search(
        r"`([^`]+)`\s+MUST\s+(?:be\s+)?(<=|<)\s*(\d+)\s+lines\b", clean_no_bold, re.IGNORECASE
    )
    if m_max_lines:
        limit = int(m_max_lines.group(3))
        if m_max_lines.group(2) == "<":
            limit = max(0, limit - 1)
        return normalize_rule(
            {
                "kind": "file_invariant",
                "statement": clean,
                "spec": {"path": None, "glob": m_max_lines.group(1), "check": "max_lines", "value": limit},
            },
            source,
        )  # type: ignore[return-value]

    # 3. Structured field checks (JSON/YAML)
    m_sf_file = re.search(
        r"`([^`]+\.(?:json|ya?ml))`\s+(?:key|field)\s+`([^`]+)`\s+MUST\s+match\s+`([^`]+)`",
        clean_no_bold,
        re.IGNORECASE,
    )
    if m_sf_file:
        fmt = "yaml" if m_sf_file.group(1).endswith((".yaml", ".yml")) else "json"
        return normalize_rule(
            {
                "kind": "structured_field",
                "statement": clean,
                "spec": {
                    "glob": m_sf_file.group(1),
                    "format": fmt,
                    "key_path": m_sf_file.group(2),
                    "op": "matches_file",
                    "value": None,
                    "ref_file": m_sf_file.group(3),
                },
            },
            source,
        )  # type: ignore[return-value]

    m_sf_eq = re.search(
        r"`([^`]+\.(?:json|ya?ml))`\s+(?:key|field)\s+`([^`]+)`\s+MUST\s+equal\s+`([^`]+)`",
        clean_no_bold,
        re.IGNORECASE,
    )
    if m_sf_eq:
        fmt = "yaml" if m_sf_eq.group(1).endswith((".yaml", ".yml")) else "json"
        return normalize_rule(
            {
                "kind": "structured_field",
                "statement": clean,
                "spec": {
                    "glob": m_sf_eq.group(1),
                    "format": fmt,
                    "key_path": m_sf_eq.group(2),
                    "op": "equals",
                    "value": _parse_yaml_scalar(m_sf_eq.group(3)),
                    "ref_file": None,
                },
            },
            source,
        )  # type: ignore[return-value]

    m_sf_exists = re.search(
        r"`([^`]+\.(?:json|ya?ml))`\s+MUST\s+have\s+(?:key|field)\s+`([^`]+)`",
        clean_no_bold,
        re.IGNORECASE,
    )
    if m_sf_exists:
        fmt = "yaml" if m_sf_exists.group(1).endswith((".yaml", ".yml")) else "json"
        return normalize_rule(
            {
                "kind": "structured_field",
                "statement": clean,
                "spec": {
                    "glob": m_sf_exists.group(1),
                    "format": fmt,
                    "key_path": m_sf_exists.group(2),
                    "op": "exists",
                    "value": None,
                    "ref_file": None,
                },
            },
            source,
        )  # type: ignore[return-value]

    # 4. Markdown invariants
    m_md_head = re.search(
        r"`([^`]+\.md)`\s+MUST\s+have\s+heading\s+`([^`]+)`", clean_no_bold, re.IGNORECASE
    )
    if m_md_head:
        return normalize_rule(
            {
                "kind": "markdown_invariant",
                "statement": clean,
                "spec": {
                    "glob": m_md_head.group(1),
                    "check": "required_heading",
                    "value": m_md_head.group(2),
                },
            },
            source,
        )  # type: ignore[return-value]

    m_md_fm = re.search(
        r"`([^`]+\.md)`\s+MUST\s+have\s+(?:YAML\s+)?frontmatter\b", clean_no_bold, re.IGNORECASE
    )
    if m_md_fm:
        return normalize_rule(
            {
                "kind": "markdown_invariant",
                "statement": clean,
                "spec": {"glob": m_md_fm.group(1), "check": "required_frontmatter", "value": "---"},
            },
            source,
        )  # type: ignore[return-value]

    m_md_callout = re.search(
        r"`([^`]+\.md)`\s+MUST\s+contain\s+callout\s+`([^`]+)`", clean_no_bold, re.IGNORECASE
    )
    if m_md_callout:
        return normalize_rule(
            {
                "kind": "markdown_invariant",
                "statement": clean,
                "spec": {
                    "glob": m_md_callout.group(1),
                    "check": "required_callout",
                    "value": m_md_callout.group(2),
                },
            },
            source,
        )  # type: ignore[return-value]

    # 5. Regex ban / require
    m_forbid_rx = re.search(
        r"(?:NEVER|MUST\s+NOT|DO\s+NOT|FORBIDDEN|PROHIBITED|TUYỆT\s+ĐỐI\s+CẤM)\s+"
        r"(?:use|contain|include|pattern)?\s*(regex\s+)?`([^`]+)`\s+(?:in|across|under)\s+`([^`]+)`",
        clean_no_bold,
        re.IGNORECASE,
    )
    if m_forbid_rx:
        is_regex = bool(m_forbid_rx.group(1))
        pat = m_forbid_rx.group(2) if is_regex else re.escape(m_forbid_rx.group(2))
        return normalize_rule(
            {
                "kind": "regex_ban",
                "statement": clean,
                "spec": {"globs": [m_forbid_rx.group(3)], "pattern": pat, "mode": "forbid", "flags": ""},
            },
            source,
        )  # type: ignore[return-value]

    m_req_rx = re.search(
        r"(?:MUST|ALWAYS)\s+(?:contain|include|match)\s+(regex\s+)?`([^`]+)`\s+(?:in|across|under)\s+`([^`]+)`",
        clean_no_bold,
        re.IGNORECASE,
    )
    if m_req_rx:
        is_regex = bool(m_req_rx.group(1))
        pat = m_req_rx.group(2) if is_regex else re.escape(m_req_rx.group(2))
        return normalize_rule(
            {
                "kind": "regex_ban",
                "statement": clean,
                "spec": {"globs": [m_req_rx.group(3)], "pattern": pat, "mode": "require", "flags": ""},
            },
            source,
        )  # type: ignore[return-value]

    # 6. Fallback: prose rule without concrete machine-checkable predicate/target
    return normalize_rule(
        {
            "kind": "advisory_manual",
            "statement": clean,
            "spec": {
                "raw_text": clean,
                "reason": "prose rule lacks concrete target path/glob or verifiable predicate",
            },
        },
        source,
    )  # type: ignore[return-value]


def _extract_structured_rules(data: Any, source: str) -> list[dict[str, Any]]:
    rules: list[dict[str, Any]] = []
    if isinstance(data, dict):
        if "rules" in data:
            raw_rules = data["rules"]
            if not isinstance(raw_rules, list):
                raise ValueError(f"'rules' in {source} must be a list")
            for idx, entry in enumerate(raw_rules):
                if not isinstance(entry, dict):
                    raise ValueError(f"Rule entry #{idx} in {source} must be a mapping")
                rules.append(normalize_rule(entry, source))
        elif "kind" in data:
            rules.append(normalize_rule(data, source))
    elif isinstance(data, list):
        for idx, entry in enumerate(data):
            if not isinstance(entry, dict):
                raise ValueError(f"Rule entry #{idx} in {source} must be a mapping")
            rules.append(normalize_rule(entry, source))
    else:
        raise ValueError(f"Structured rule input in {source} must be a mapping or list")
    return rules


def scan_inputs(input_paths: list[Path], base_root: Path | None = None) -> dict[str, Any]:
    """Scan markdown docs and structured YAML/JSON rule specs into a deduplicated manifest."""
    files: list[Path] = []
    for p in input_paths:
        if p.is_dir():
            for child in sorted(p.rglob("*")):
                if child.is_file() and child.suffix.lower() in {".md", ".json", ".yaml", ".yml"}:
                    if not (set(child.parts) & SKIP_DIRS):
                        files.append(child)
        elif p.is_file():
            files.append(p)
        else:
            raise FileNotFoundError(f"Input path does not exist: {p}")

    merged: dict[str, dict[str, Any]] = {}

    def _add_rule(rule: dict[str, Any]) -> None:
        rid = rule["rule_id"]
        if rid in merged:
            existing = merged[rid]
            existing["sources"] = sorted(set(existing["sources"]) | set(rule["sources"]))
        else:
            merged[rid] = rule

    for fpath in files:
        try:
            rel = fpath.relative_to(base_root).as_posix() if base_root and fpath.is_relative_to(base_root) else fpath.as_posix()
        except Exception:
            rel = fpath.as_posix()

        text = fpath.read_text(encoding="utf-8", errors="replace")
        suf = fpath.suffix.lower()
        if suf == ".json":
            data = json.loads(text)
            for r in _extract_structured_rules(data, f"{rel}:1"):
                _add_rule(r)
            continue
        if suf in {".yaml", ".yml"}:
            data = parse_yaml_stdlib(text)
            for r in _extract_structured_rules(data, f"{rel}:1"):
                _add_rule(r)
            continue

        # Markdown ingestion: fenced deterministify blocks + normative prose lines outside fences
        in_fence = False
        fence_lang = ""
        fence_start_line = 0
        fence_buf: list[str] = []
        for lineno, raw_line in enumerate(text.splitlines(), start=1):
            stripped = raw_line.strip()
            if stripped.startswith("```"):
                if not in_fence:
                    in_fence = True
                    fence_lang = stripped[3:].strip().lower()
                    fence_start_line = lineno
                    fence_buf = []
                else:
                    block_text = "\n".join(fence_buf)
                    if "deterministify" in fence_lang:
                        if fence_lang.startswith("json"):
                            data = json.loads(block_text)
                        else:
                            data = parse_yaml_stdlib(block_text)
                        for r in _extract_structured_rules(data, f"{rel}:{fence_start_line}"):
                            _add_rule(r)
                    in_fence = False
                    fence_lang = ""
                    fence_buf = []
                continue

            if in_fence:
                fence_buf.append(raw_line)
                continue

            if NORMATIVE_TRIGGER_RE.search(raw_line):
                rule = _classify_markdown_line(raw_line, f"{rel}:{lineno}")
                _add_rule(rule)

    rules_list = sorted(merged.values(), key=lambda r: (r["kind"], r["rule_id"]))
    counts = {k: sum(1 for r in rules_list if r["kind"] == k) for k in ALL_KINDS}
    return {
        "schema_version": "1.0",
        "rule_count": len(rules_list),
        "counts_by_kind": counts,
        "rules": rules_list,
    }


def _is_safe_rel_path_or_glob(raw: Any) -> bool:
    if not isinstance(raw, str):
        return False
    norm = raw.strip().replace("\\", "/")
    while norm.startswith("./"):
        norm = norm[2:]
    if not norm:
        return False
    if norm.startswith("/") or re.match(r"^[A-Za-z]:", norm) or Path(norm).is_absolute():
        return False
    if ".." in norm.split("/"):
        return False
    return True


def _resolve_repo_target(repo_root: Path, raw: Any) -> tuple[Path | None, str | None]:
    if not _is_safe_rel_path_or_glob(raw):
        return None, f"Unsafe or escaping path rejected: {raw!r}"
    norm = str(raw).strip().replace("\\", "/")
    while norm.startswith("./"):
        norm = norm[2:]
    root_resolved = repo_root.resolve()
    try:
        cand = repo_root / norm
        cand_resolved = cand.resolve()
    except (OSError, ValueError, RuntimeError) as exc:
        return None, f"Invalid path {raw!r}: {exc}"
    if not cand_resolved.is_relative_to(root_resolved):
        return None, f"Path escapes repository root: {raw!r}"
    return cand, None


def _parse_strict_int(val: Any) -> int | None:
    if val is None or isinstance(val, bool):
        return None
    if isinstance(val, int):
        return val
    if isinstance(val, str) and re.fullmatch(r"-?\d+", val.strip()):
        return int(val.strip())
    return None


def _glob_files(repo_root: Path, patterns: list[str], exclude_globs: list[str] | None = None, exclude_names: list[str] | None = None) -> list[Path]:
    matched: set[Path] = set()
    ex_globs = exclude_globs or []
    ex_names = set(exclude_names or [])
    root_resolved = repo_root.resolve()
    for pat in patterns:
        if not _is_safe_rel_path_or_glob(pat):
            continue
        norm_pat = pat.strip().replace("\\", "/")
        while norm_pat.startswith("./"):
            norm_pat = norm_pat[2:]
        try:
            candidates = list(repo_root.glob(norm_pat))
        except (OSError, ValueError, NotImplementedError):
            continue
        for candidate in candidates:
            try:
                if not candidate.resolve().is_relative_to(root_resolved):
                    continue
            except (OSError, ValueError, RuntimeError):
                continue
            if not candidate.is_file():
                continue
            rel_obj = candidate.relative_to(repo_root)
            rel = rel_obj.as_posix()
            if set(rel_obj.parts) & SKIP_DIRS:
                continue
            if candidate.name in ex_names:
                continue
            if any(fnmatch.fnmatch(rel, ex) for ex in ex_globs):
                continue
            matched.add(candidate)
    return sorted(matched)


def _get_nested_key(data: Any, key_path: str) -> tuple[bool, Any]:
    cur = data
    for part in key_path.split("."):
        if isinstance(cur, dict) and part in cur:
            cur = cur[part]
        else:
            return False, None
    return True, cur


def evaluate_rule(rule: dict[str, Any], repo_root: Path) -> dict[str, Any]:
    """Evaluate a single rule dictionary against repo_root."""
    if not isinstance(rule, dict):
        raise ValueError("Rule must be a dictionary")
    kind = rule.get("kind")
    spec = rule.get("spec")
    raw_rid = rule.get("rule_id")
    if isinstance(raw_rid, str) and raw_rid.strip():
        rid = raw_rid
    elif raw_rid is None or (isinstance(raw_rid, str) and not raw_rid.strip()):
        rid = compute_rule_id(str(kind or "unknown"), spec if isinstance(spec, dict) else {})
    else:
        rid = str(raw_rid)
    violations: list[str] = []

    if raw_rid is not None and not isinstance(raw_rid, str):
        violations.append(f"Rule 'rule_id' must be a string, got {type(raw_rid).__name__}")

    if not isinstance(spec, dict):
        violations.append(f"Rule {kind!r} requires a mapping 'spec'")
        return {"rule_id": rid, "kind": str(kind or ""), "status": "fail", "violations": violations}

    if kind == "advisory_manual":
        if violations:
            return {"rule_id": rid, "kind": kind, "status": "fail", "violations": violations}
        return {"rule_id": rid, "kind": kind, "status": "advisory", "violations": []}

    if kind == "regex_ban":
        flags = 0
        fstr = str(spec.get("flags", ""))
        if "i" in fstr:
            flags |= re.IGNORECASE
        if "m" in fstr:
            flags |= re.MULTILINE
        pat = spec.get("pattern")
        if not isinstance(pat, str):
            violations.append(f"regex_ban 'pattern' must be a string, got {type(pat).__name__}")
            rx = None
        else:
            try:
                rx = re.compile(pat, flags)
            except re.error as exc:
                violations.append(f"Invalid regex /{pat}/: {exc}")
                rx = None
        if rx is not None:
            mode = spec.get("mode", "forbid")
            globs = spec.get("globs", [])
            ex_globs = spec.get("exclude_globs")
            if not isinstance(globs, list) or not all(isinstance(g, str) for g in globs):
                violations.append(f"regex_ban 'globs' requires a list of strings, got {type(globs).__name__}")
            elif ex_globs is not None and (not isinstance(ex_globs, list) or not all(isinstance(g, str) for g in ex_globs)):
                violations.append(f"regex_ban 'exclude_globs' requires a list of strings, got {type(ex_globs).__name__}")
            else:
                unsafe_globs = [g for g in globs if not _is_safe_rel_path_or_glob(g)]
                for ug in unsafe_globs:
                    violations.append(f"Unsafe or escaping glob rejected: {ug!r}")
                files = _glob_files(repo_root, globs, ex_globs)
                if not files and not unsafe_globs:
                    violations.append(f"No files matched globs {globs}")
                for fpath in files:
                    rel = fpath.relative_to(repo_root).as_posix()
                    text = fpath.read_text(encoding="utf-8", errors="replace")
                    if mode == "forbid":
                        for lineno, ln in enumerate(text.splitlines(), start=1):
                            if rx.search(ln):
                                violations.append(f"{rel}:{lineno}: matched forbidden pattern /{pat}/")
                    else:
                        if not rx.search(text):
                            violations.append(f"{rel}: missing required pattern /{pat}/")

    elif kind == "file_invariant":
        check = spec.get("check", "exists")
        rel_path = spec.get("path")
        glob_pat = spec.get("glob")
        raw_ex_names = spec.get("exclude_names")
        if raw_ex_names is not None and (not isinstance(raw_ex_names, (list, tuple, set)) or not all(isinstance(x, str) for x in raw_ex_names)):
            violations.append(f"file_invariant 'exclude_names' requires a list of strings, got {type(raw_ex_names).__name__}")
        else:
            ex_names = set(raw_ex_names or [])
            if check == "exists":
                target, err = _resolve_repo_target(repo_root, rel_path)
                if err or target is None:
                    violations.append(err or f"Invalid path: {rel_path}")
                elif not target.exists():
                    violations.append(f"Required path missing: {rel_path}")
            elif check == "not_exists":
                if rel_path is None and glob_pat is None:
                    violations.append("file_invariant 'not_exists' requires 'path' or 'glob'")
                if rel_path is not None:
                    target, err = _resolve_repo_target(repo_root, rel_path)
                    if err or target is None:
                        violations.append(err or f"Invalid path: {rel_path}")
                    elif target.exists():
                        violations.append(f"Forbidden path exists: {rel_path}")
                if glob_pat is not None:
                    if not _is_safe_rel_path_or_glob(glob_pat):
                        violations.append(f"Unsafe or escaping glob rejected: {glob_pat!r}")
                    else:
                        for f in _glob_files(repo_root, [str(glob_pat)], exclude_names=list(ex_names)):
                            violations.append(f"Forbidden file exists: {f.relative_to(repo_root).as_posix()}")
            elif check in ("exact_count", "max_count", "min_count"):
                expected = _parse_strict_int(spec.get("value"))
                if expected is None:
                    violations.append(f"Invalid integer value {spec.get('value')!r} for '{check}'")
                elif not _is_safe_rel_path_or_glob(glob_pat):
                    violations.append(f"Unsafe or escaping glob rejected: {glob_pat!r}")
                else:
                    files = _glob_files(repo_root, [str(glob_pat)], exclude_names=list(ex_names))
                    cnt = len(files)
                    if check == "exact_count" and cnt != expected:
                        violations.append(f"Expected exactly {expected} file(s) for '{glob_pat}', found {cnt}")
                    elif check == "max_count" and cnt > expected:
                        violations.append(f"Expected <= {expected} file(s) for '{glob_pat}', found {cnt}")
                    elif check == "min_count" and cnt < expected:
                        violations.append(f"Expected >= {expected} file(s) for '{glob_pat}', found {cnt}")
            elif check == "max_lines":
                limit = _parse_strict_int(spec.get("value"))
                target_pat = glob_pat if glob_pat is not None else rel_path
                if limit is None:
                    violations.append(f"Invalid integer value {spec.get('value')!r} for 'max_lines'")
                elif not _is_safe_rel_path_or_glob(target_pat):
                    violations.append(f"Unsafe or escaping path/glob rejected: {target_pat!r}")
                else:
                    files = _glob_files(repo_root, [str(target_pat)], exclude_names=list(ex_names))
                    for f in files:
                        nlines = len(f.read_text(encoding="utf-8", errors="replace").splitlines())
                        if nlines > limit:
                            violations.append(
                                f"{f.relative_to(repo_root).as_posix()}: {nlines} lines exceeds max {limit}"
                            )
            elif check == "forbidden_extensions":
                raw_exts = spec.get("value")
                if not isinstance(raw_exts, (list, tuple, set)):
                    violations.append(
                        f"{glob_pat}: file_invariant 'forbidden_extensions' requires a list value, got {type(raw_exts).__name__}"
                    )
                elif not _is_safe_rel_path_or_glob(glob_pat):
                    violations.append(f"Unsafe or escaping glob rejected: {glob_pat!r}")
                else:
                    exts = {str(e).lower() for e in raw_exts}
                    files = _glob_files(repo_root, [str(glob_pat)], exclude_names=list(ex_names))
                    for f in files:
                        if f.suffix.lower() in exts:
                            violations.append(f"{f.relative_to(repo_root).as_posix()}: forbidden extension {f.suffix}")
            else:
                violations.append(f"Unknown file_invariant check: {check!r}")

    elif kind == "structured_field":
        key_path = spec.get("key_path")
        if not isinstance(key_path, str) or not key_path:
            violations.append("structured_field requires non-empty string 'key_path'")
            files = []
        elif not _is_safe_rel_path_or_glob(spec.get("glob")):
            violations.append(f"Unsafe or escaping glob rejected: {spec.get('glob')!r}")
            files = []
        else:
            files = _glob_files(repo_root, [spec["glob"]])
            if not files:
                violations.append(f"No structured files matched '{spec['glob']}'")
        for f in files:
            rel = f.relative_to(repo_root).as_posix()
            raw = f.read_text(encoding="utf-8", errors="replace")
            try:
                data = json.loads(raw) if spec.get("format", "json") == "json" else parse_yaml_stdlib(raw)
            except (json.JSONDecodeError, ValueError) as exc:
                violations.append(f"{rel}: failed to parse {spec.get('format', 'json')}: {exc}")
                continue
            found, actual = _get_nested_key(data, key_path)
            op = spec.get("op", "exists")
            if not found:
                violations.append(f"{rel}: missing key '{key_path}'")
                continue
            if op == "exists":
                pass
            elif op == "equals":
                if actual != spec.get("value"):
                    violations.append(f"{rel}: '{key_path}'={actual!r} != {spec.get('value')!r}")
            elif op == "in":
                allowed = spec.get("value")
                if not isinstance(allowed, (list, tuple, set)):
                    violations.append(
                        f"{rel}: structured_field 'in' requires a list value, got {type(allowed).__name__}"
                    )
                elif actual not in allowed:
                    violations.append(f"{rel}: '{key_path}'={actual!r} not in {allowed!r}")
            elif op == "matches_file":
                ref_raw = spec.get("ref_file")
                ref, err = _resolve_repo_target(repo_root, ref_raw)
                if err:
                    violations.append(f"{rel}: {err}")
                elif ref is None or not ref.is_file():
                    violations.append(f"{rel}: reference file missing: {ref_raw}")
                else:
                    expected_val = ref.read_text(encoding="utf-8", errors="replace").strip()
                    if str(actual).strip() != expected_val:
                        violations.append(
                            f"{rel}: '{key_path}'={actual!r} != {ref_raw} ({expected_val!r})"
                        )
            elif op == "matches_regex":
                try:
                    if not re.search(str(spec.get("value", "")), str(actual)):
                        violations.append(f"{rel}: '{key_path}'={actual!r} failed regex {spec.get('value')!r}")
                except re.error as exc:
                    violations.append(f"{rel}: invalid regex {spec.get('value')!r}: {exc}")
            else:
                violations.append(f"{rel}: unknown structured_field op: {op!r}")

    elif kind == "markdown_invariant":
        check = spec.get("check", "required_heading")
        val = str(spec.get("value", ""))
        raw_ex_names = spec.get("exclude_names")
        if raw_ex_names is not None and (not isinstance(raw_ex_names, (list, tuple, set)) or not all(isinstance(x, str) for x in raw_ex_names)):
            violations.append(f"markdown_invariant 'exclude_names' requires a list of strings, got {type(raw_ex_names).__name__}")
            files = []
        elif not _is_safe_rel_path_or_glob(spec.get("glob")):
            violations.append(f"Unsafe or escaping glob rejected: {spec.get('glob')!r}")
            files = []
        else:
            files = _glob_files(repo_root, [spec["glob"]], exclude_names=list(raw_ex_names or []))
            if not files:
                violations.append(f"No markdown files matched '{spec['glob']}'")
        for f in files:
            rel = f.relative_to(repo_root).as_posix()
            text = f.read_text(encoding="utf-8", errors="replace")
            if check == "required_heading":
                if not re.search(rf"(?m)^{re.escape(val)}\s*$", text):
                    violations.append(f"{rel}: missing required heading '{val}'")
            elif check == "required_frontmatter":
                lines = text.splitlines()
                if not lines or lines[0].strip() != "---" or "---" not in [ln.strip() for ln in lines[1:]]:
                    violations.append(f"{rel}: missing valid YAML frontmatter delimiters")
            elif check == "required_callout":
                if val not in text:
                    violations.append(f"{rel}: missing required callout '{val}'")
            elif check == "forbidden_text":
                if val in text:
                    violations.append(f"{rel}: contains forbidden text '{val}'")
            elif check == "required_regex":
                try:
                    if not re.search(val, text):
                        violations.append(f"{rel}: missing required pattern /{val}/")
                except re.error as exc:
                    violations.append(f"{rel}: invalid regex {val!r}: {exc}")
            else:
                violations.append(f"{rel}: unknown markdown_invariant check: {check!r}")

    else:
        violations.append(f"Unknown rule kind: {kind!r}")

    return {
        "rule_id": rid,
        "kind": kind,
        "status": "fail" if violations else "pass",
        "violations": violations,
    }


def verify_manifest(manifest: dict[str, Any], repo_root: Path, *, strict: bool = False) -> dict[str, Any]:
    if not isinstance(manifest, dict) or not isinstance(manifest.get("rules"), list):
        raise ValueError("Manifest must be a JSON object with a 'rules' list")
    results: list[dict[str, Any]] = []
    failed_rules = 0
    advisory_rules = 0
    for idx, rule in enumerate(manifest["rules"]):
        if not isinstance(rule, dict):
            raise ValueError(f"Manifest rule #{idx} must be an object")
        res = evaluate_rule(rule, repo_root)
        if res["status"] == "fail":
            failed_rules += 1
        elif res["status"] == "advisory":
            advisory_rules += 1
            if strict:
                res["status"] = "fail"
                stmt = rule.get("statement") or rule.get("title") or res["rule_id"]
                res["violations"] = [f"Strict mode: unmechanized advisory rule '{stmt}'"]
                failed_rules += 1
        results.append(res)

    return {
        "schema_version": "1.0",
        "ok": failed_rules == 0,
        "repo_root": str(repo_root),
        "strict": strict,
        "total_rules": len(results),
        "failed_rules": failed_rules,
        "advisory_rules": advisory_rules,
        "results": results,
    }


_EVALUATOR_BODY = '''
SKIP_DIRS = {".git", "__pycache__", "node_modules", ".pytest_cache", ".venv", "venv"}


def _strip_yaml_comment(line: str) -> str:
    in_s = False
    in_d = False
    for i, ch in enumerate(line):
        if ch == "'" and not in_d:
            in_s = not in_s
        elif ch == '"' and not in_s:
            in_d = not in_d
        elif ch == "#" and not in_s and not in_d:
            if i == 0 or line[i - 1].isspace():
                return line[:i].rstrip()
    return line.rstrip()


def _parse_yaml_scalar(raw: str):
    val = raw.strip()
    if not val:
        return ""
    if (val.startswith('"') and val.endswith('"')) or (val.startswith("'") and val.endswith("'")):
        if val[0] == '"':
            try:
                return json.loads(val)
            except Exception:
                return val[1:-1]
        return val[1:-1]
    low = val.lower()
    if low in ("null", "~"):
        return None
    if low == "true":
        return True
    if low == "false":
        return False
    if re.fullmatch(r"-?\\d+", val):
        return int(val)
    if re.fullmatch(r"-?\\d+\\.\\d+", val):
        return float(val)
    if val == "{}":
        return {}
    return val


def _split_flow_list(raw: str) -> list:
    inner = raw[1:-1].strip()
    if not inner:
        return []
    items = []
    buf = []
    in_s = False
    in_d = False
    for ch in inner:
        if ch == "'" and not in_d:
            in_s = not in_s
            buf.append(ch)
        elif ch == '"' and not in_s:
            in_d = not in_d
            buf.append(ch)
        elif ch == "," and not in_s and not in_d:
            tok = "".join(buf).strip()
            if tok:
                items.append(_parse_yaml_scalar(tok))
            buf = []
        else:
            buf.append(ch)
    tok = "".join(buf).strip()
    if tok:
        items.append(_parse_yaml_scalar(tok))
    return items


def _parse_yaml_value(raw: str):
    val = raw.strip()
    if val.startswith("[") and val.endswith("]"):
        return _split_flow_list(val)
    return _parse_yaml_scalar(val)


def _parse_yaml_min(text: str):
    text = text.lstrip("\ufeff")
    tokens = []
    for raw_line in text.splitlines():
        cleaned = _strip_yaml_comment(raw_line)
        stripped = cleaned.strip()
        if not stripped:
            continue
        indent = len(cleaned) - len(cleaned.lstrip(" "))
        tokens.append((indent, stripped))
    if not tokens:
        return {}

    def _walk(idx: int, exp_ind: int):
        if idx >= len(tokens):
            return {}, idx
        _, first = tokens[idx]
        if first == "-" or first.startswith("- "):
            arr = []
            while idx < len(tokens):
                ind, content = tokens[idx]
                if ind != exp_ind or not (content == "-" or content.startswith("- ")):
                    break
                item_raw = content[1:].strip() if content == "-" else content[2:].strip()
                idx += 1
                if not item_raw:
                    if idx < len(tokens) and tokens[idx][0] > ind:
                        child, idx = _walk(idx, tokens[idx][0])
                        arr.append(child)
                    else:
                        arr.append(None)
                elif ":" in item_raw and not item_raw.startswith(('"', "'", "[")):
                    k, v = item_raw.split(":", 1)
                    entry = {}
                    v = v.strip()
                    if v:
                        entry[k.strip()] = _parse_yaml_value(v)
                    elif idx < len(tokens) and tokens[idx][0] > ind:
                        child, idx = _walk(idx, tokens[idx][0])
                        entry[k.strip()] = child
                    else:
                        entry[k.strip()] = None
                    if idx < len(tokens) and tokens[idx][0] > ind:
                        extra, idx = _walk(idx, tokens[idx][0])
                        if isinstance(extra, dict):
                            entry.update(extra)
                    arr.append(entry)
                else:
                    arr.append(_parse_yaml_value(item_raw))
            return arr, idx

        out = {}
        while idx < len(tokens):
            ind, content = tokens[idx]
            if ind < exp_ind or ind > exp_ind:
                break
            if content == "-" or content.startswith("- "):
                break
            if ":" not in content:
                idx += 1
                continue
            k, rv = content.split(":", 1)
            k = str(_parse_yaml_scalar(k.strip()))
            rv = rv.strip()
            idx += 1
            if rv:
                out[k] = _parse_yaml_value(rv)
            elif idx < len(tokens) and tokens[idx][0] > ind:
                child, idx = _walk(idx, tokens[idx][0])
                out[k] = child
            else:
                out[k] = None
        return out, idx

    parsed, _ = _walk(0, tokens[0][0])
    return parsed


def _is_safe_rel(raw) -> bool:
    if not isinstance(raw, str):
        return False
    norm = raw.strip().replace("\\\\", "/")
    while norm.startswith("./"):
        norm = norm[2:]
    if not norm:
        return False
    if norm.startswith("/") or re.match(r"^[A-Za-z]:", norm) or Path(norm).is_absolute():
        return False
    if ".." in norm.split("/"):
        return False
    return True


def _resolve_target(repo_root: Path, raw):
    if not _is_safe_rel(raw):
        return None, f"Unsafe or escaping path rejected: {raw!r}"
    norm = str(raw).strip().replace("\\\\", "/")
    while norm.startswith("./"):
        norm = norm[2:]
    root_resolved = repo_root.resolve()
    try:
        cand = repo_root / norm
        cand_resolved = cand.resolve()
    except (OSError, ValueError, RuntimeError) as exc:
        return None, f"Invalid path {raw!r}: {exc}"
    if not cand_resolved.is_relative_to(root_resolved):
        return None, f"Path escapes repository root: {raw!r}"
    return cand, None


def _parse_int(val):
    if val is None or isinstance(val, bool):
        return None
    if isinstance(val, int):
        return val
    if isinstance(val, str) and re.fullmatch(r"-?\\d+", val.strip()):
        return int(val.strip())
    return None


def _glob_files(repo_root: Path, patterns: list[str], exclude_globs=None, exclude_names=None) -> list[Path]:
    matched: set[Path] = set()
    ex_globs = exclude_globs or []
    ex_names = set(exclude_names or [])
    root_resolved = repo_root.resolve()
    for pat in patterns:
        if not _is_safe_rel(pat):
            continue
        norm_pat = pat.strip().replace("\\\\", "/")
        while norm_pat.startswith("./"):
            norm_pat = norm_pat[2:]
        try:
            candidates = list(repo_root.glob(norm_pat))
        except (OSError, ValueError, NotImplementedError):
            continue
        for candidate in candidates:
            try:
                if not candidate.resolve().is_relative_to(root_resolved):
                    continue
            except (OSError, ValueError, RuntimeError):
                continue
            if not candidate.is_file():
                continue
            rel_obj = candidate.relative_to(repo_root)
            rel = rel_obj.as_posix()
            if set(rel_obj.parts) & SKIP_DIRS:
                continue
            if candidate.name in ex_names:
                continue
            if any(fnmatch.fnmatch(rel, ex) for ex in ex_globs):
                continue
            matched.add(candidate)
    return sorted(matched)


def _get_key(data, key_path: str):
    cur = data
    for part in key_path.split("."):
        if isinstance(cur, dict) and part in cur:
            cur = cur[part]
        else:
            return False, None
    return True, cur


def check_rule(rule: dict, repo_root: Path) -> list[str]:
    if not isinstance(rule, dict):
        return ["Rule must be a dictionary"]
    kind = rule.get("kind")
    spec = rule.get("spec")
    if not isinstance(spec, dict):
        return [f"Rule {kind!r} requires a mapping 'spec'"]
    violations: list[str] = []
    if kind == "regex_ban":
        flags = (re.IGNORECASE if "i" in str(spec.get("flags", "")) else 0) | (re.MULTILINE if "m" in str(spec.get("flags", "")) else 0)
        pat = spec.get("pattern")
        if not isinstance(pat, str):
            violations.append(f"regex_ban 'pattern' must be a string, got {type(pat).__name__}")
            rx = None
        else:
            try:
                rx = re.compile(pat, flags)
            except re.error as exc:
                violations.append(f"Invalid regex /{pat}/: {exc}")
                rx = None
        if rx is not None:
            globs = spec.get("globs", [])
            ex_globs = spec.get("exclude_globs")
            if not isinstance(globs, list) or not all(isinstance(g, str) for g in globs):
                violations.append(f"regex_ban 'globs' requires a list of strings, got {type(globs).__name__}")
            elif ex_globs is not None and (not isinstance(ex_globs, list) or not all(isinstance(g, str) for g in ex_globs)):
                violations.append(f"regex_ban 'exclude_globs' requires a list of strings, got {type(ex_globs).__name__}")
            else:
                unsafe_globs = [g for g in globs if not _is_safe_rel(g)]
                for ug in unsafe_globs:
                    violations.append(f"Unsafe or escaping glob rejected: {ug!r}")
                files = _glob_files(repo_root, globs, ex_globs)
                if not files and not unsafe_globs:
                    violations.append(f"No files matched {globs}")
                for f in files:
                    rel = f.relative_to(repo_root).as_posix()
                    text = f.read_text(encoding="utf-8", errors="replace")
                    if spec.get("mode", "forbid") == "forbid":
                        for lineno, ln in enumerate(text.splitlines(), start=1):
                            if rx.search(ln):
                                violations.append(f"{rel}:{lineno}: matched forbidden /{pat}/")
                    elif not rx.search(text):
                        violations.append(f"{rel}: missing required /{pat}/")
    elif kind == "file_invariant":
        chk = spec.get("check", "exists")
        raw_ex_names = spec.get("exclude_names")
        if raw_ex_names is not None and (not isinstance(raw_ex_names, (list, tuple, set)) or not all(isinstance(x, str) for x in raw_ex_names)):
            violations.append(f"file_invariant 'exclude_names' requires a list of strings, got {type(raw_ex_names).__name__}")
        elif chk == "exists":
            target, err = _resolve_target(repo_root, spec.get("path"))
            if err or target is None:
                violations.append(err or f"Invalid path: {spec.get('path')}")
            elif not target.exists():
                violations.append(f"Missing required path: {spec.get('path')}")
        elif chk == "not_exists":
            if spec.get("path") is None and spec.get("glob") is None:
                violations.append("file_invariant 'not_exists' requires 'path' or 'glob'")
            if spec.get("path") is not None:
                target, err = _resolve_target(repo_root, spec.get("path"))
                if err or target is None:
                    violations.append(err or f"Invalid path: {spec.get('path')}")
                elif target.exists():
                    violations.append(f"Forbidden path exists: {spec.get('path')}")
            if spec.get("glob") is not None:
                if not _is_safe_rel(spec.get("glob")):
                    violations.append(f"Unsafe or escaping glob rejected: {spec.get('glob')!r}")
                else:
                    for f in _glob_files(repo_root, [str(spec["glob"])], exclude_names=raw_ex_names):
                        violations.append(f"Forbidden file exists: {f.relative_to(repo_root).as_posix()}")
        elif chk in ("exact_count", "max_count", "min_count"):
            exp = _parse_int(spec.get("value"))
            if exp is None:
                violations.append(f"Invalid integer value {spec.get('value')!r} for '{chk}'")
            elif not _is_safe_rel(spec.get("glob")):
                violations.append(f"Unsafe or escaping glob rejected: {spec.get('glob')!r}")
            else:
                cnt = len(_glob_files(repo_root, [str(spec["glob"])], exclude_names=raw_ex_names))
                if chk == "exact_count" and cnt != exp:
                    violations.append(f"Count {cnt} != {exp} for {spec['glob']}")
                elif chk == "max_count" and cnt > exp:
                    violations.append(f"Count {cnt} > {exp} for {spec['glob']}")
                elif chk == "min_count" and cnt < exp:
                    violations.append(f"Count {cnt} < {exp} for {spec['glob']}")
        elif chk == "max_lines":
            lim = _parse_int(spec.get("value"))
            target_pat = spec.get("glob") if spec.get("glob") is not None else spec.get("path")
            if lim is None:
                violations.append(f"Invalid integer value {spec.get('value')!r} for 'max_lines'")
            elif not _is_safe_rel(target_pat):
                violations.append(f"Unsafe or escaping path/glob rejected: {target_pat!r}")
            else:
                for f in _glob_files(repo_root, [str(target_pat)], exclude_names=raw_ex_names):
                    n = len(f.read_text(encoding="utf-8", errors="replace").splitlines())
                    if n > lim:
                        violations.append(f"{f.relative_to(repo_root).as_posix()}: {n} > {lim} lines")
        elif chk == "forbidden_extensions":
            raw_exts = spec.get("value")
            if not isinstance(raw_exts, (list, tuple, set)):
                violations.append(
                    f"{spec.get('glob')}: file_invariant 'forbidden_extensions' requires a list value, got {type(raw_exts).__name__}"
                )
            elif not _is_safe_rel(spec.get("glob")):
                violations.append(f"Unsafe or escaping glob rejected: {spec.get('glob')!r}")
            else:
                exts = {str(e).lower() for e in raw_exts}
                for f in _glob_files(repo_root, [str(spec["glob"])], exclude_names=raw_ex_names):
                    if f.suffix.lower() in exts:
                        violations.append(f"{f.relative_to(repo_root).as_posix()}: forbidden extension {f.suffix}")
        else:
            violations.append(f"Unknown file_invariant check: {chk!r}")
    elif kind == "structured_field":
        key_path = spec.get("key_path")
        if not isinstance(key_path, str) or not key_path:
            violations.append("structured_field requires non-empty string 'key_path'")
            files = []
        elif not _is_safe_rel(spec.get("glob")):
            violations.append(f"Unsafe or escaping glob rejected: {spec.get('glob')!r}")
            files = []
        else:
            files = _glob_files(repo_root, [spec["glob"]])
            if not files:
                violations.append(f"No structured files matched {spec['glob']}")
        for f in files:
            rel = f.relative_to(repo_root).as_posix()
            raw = f.read_text(encoding="utf-8", errors="replace")
            try:
                data = json.loads(raw) if spec.get("format", "json") == "json" else _parse_yaml_min(raw)
            except (json.JSONDecodeError, ValueError) as exc:
                violations.append(f"{rel}: failed to parse {spec.get('format', 'json')}: {exc}")
                continue
            ok, val = _get_key(data, key_path)
            if not ok:
                violations.append(f"{rel}: missing key {key_path}")
                continue
            op = spec.get("op", "exists")
            if op == "exists":
                pass
            elif op == "equals":
                if val != spec.get("value"):
                    violations.append(f"{rel}: {key_path}={val!r} != {spec.get('value')!r}")
            elif op == "in":
                allowed = spec.get("value")
                if not isinstance(allowed, (list, tuple, set)):
                    violations.append(
                        f"{rel}: structured_field 'in' requires a list value, got {type(allowed).__name__}"
                    )
                elif val not in allowed:
                    violations.append(f"{rel}: {key_path}={val!r} not in {allowed!r}")
            elif op == "matches_file":
                ref_name = spec.get("ref_file")
                ref, err = _resolve_target(repo_root, ref_name)
                if err:
                    violations.append(f"{rel}: {err}")
                elif ref is None or not ref.is_file():
                    violations.append(f"{rel}: reference file missing: {ref_name}")
                else:
                    ref_val = ref.read_text(encoding="utf-8", errors="replace").strip()
                    if str(val).strip() != ref_val:
                        violations.append(f"{rel}: {key_path}={val!r} != {ref_name} ({ref_val!r})")
            elif op == "matches_regex":
                try:
                    if not re.search(str(spec.get("value", "")), str(val)):
                        violations.append(f"{rel}: {key_path}={val!r} failed regex")
                except re.error as exc:
                    violations.append(f"{rel}: invalid regex {spec.get('value')!r}: {exc}")
            else:
                violations.append(f"{rel}: unknown structured_field op: {op!r}")
    elif kind == "markdown_invariant":
        raw_ex_names = spec.get("exclude_names")
        if raw_ex_names is not None and (not isinstance(raw_ex_names, (list, tuple, set)) or not all(isinstance(x, str) for x in raw_ex_names)):
            violations.append(f"markdown_invariant 'exclude_names' requires a list of strings, got {type(raw_ex_names).__name__}")
            files = []
        elif not _is_safe_rel(spec.get("glob")):
            violations.append(f"Unsafe or escaping glob rejected: {spec.get('glob')!r}")
            files = []
        else:
            files = _glob_files(repo_root, [spec["glob"]], exclude_names=list(raw_ex_names or []))
            if not files:
                violations.append(f"No markdown files matched {spec['glob']}")
        chk = spec.get("check", "required_heading")
        val = str(spec.get("value", ""))
        for f in files:
            rel = f.relative_to(repo_root).as_posix()
            text = f.read_text(encoding="utf-8", errors="replace")
            if chk == "required_heading":
                if not re.search(rf"(?m)^{re.escape(val)}\\s*$", text):
                    violations.append(f"{rel}: missing heading {val!r}")
            elif chk == "required_frontmatter":
                lines = text.splitlines()
                if not lines or lines[0].strip() != "---" or "---" not in [ln.strip() for ln in lines[1:]]:
                    violations.append(f"{rel}: missing frontmatter")
            elif chk == "required_callout":
                if val not in text:
                    violations.append(f"{rel}: missing callout {val!r}")
            elif chk == "forbidden_text":
                if val in text:
                    violations.append(f"{rel}: contains forbidden {val!r}")
            elif chk == "required_regex":
                try:
                    if not re.search(val, text):
                        violations.append(f"{rel}: missing regex {val!r}")
                except re.error as exc:
                    violations.append(f"{rel}: invalid regex {val!r}: {exc}")
            else:
                violations.append(f"{rel}: unknown markdown_invariant check: {chk!r}")
    else:
        violations.append(f"Unknown rule kind: {kind!r}")
    return violations
'''


def verify_ast_safety(code: str) -> None:
    tree = ast.parse(code)
    banned = {"eval", "exec", "compile"}
    for node in ast.walk(tree):
        if isinstance(node, ast.Call):
            if isinstance(node.func, ast.Name) and node.func.id in banned:
                raise ValueError(f"Generated code contains forbidden call '{node.func.id}()'")
            for kw in node.keywords:
                if kw.arg == "shell" and isinstance(kw.value, ast.Constant) and kw.value.value is True:
                    raise ValueError("Generated code contains shell=True")


def _prepare_manifest_rules(manifest: Any) -> list[dict[str, Any]]:
    if not isinstance(manifest, dict):
        raise ValueError("Manifest must be a JSON object")
    raw_rules = manifest.get("rules")
    if not isinstance(raw_rules, list):
        raise ValueError("Manifest 'rules' must be a list")
    prepared: list[dict[str, Any]] = []
    for idx, raw_rule in enumerate(raw_rules):
        if not isinstance(raw_rule, dict):
            raise ValueError(f"Manifest rule #{idx} must be an object")
        kind = raw_rule.get("kind")
        if not isinstance(kind, str) or kind not in ALL_KINDS:
            raise ValueError(f"Unknown rule kind: {kind!r}")
        spec = raw_rule.get("spec")
        if not isinstance(spec, dict):
            raise ValueError(f"Rule #{idx} ({kind!r}) requires a mapping 'spec'")
        raw_rid = raw_rule.get("rule_id")
        if raw_rid is None or (isinstance(raw_rid, str) and not raw_rid.strip()):
            rid = compute_rule_id(kind, spec)
        elif isinstance(raw_rid, str):
            rid = raw_rid
        else:
            raise ValueError(f"Rule #{idx} 'rule_id' must be a non-empty string")
        rule_copy = dict(raw_rule)
        rule_copy["rule_id"] = rid
        prepared.append(rule_copy)
    return prepared


def render_test_file(manifest: dict[str, Any]) -> str:
    rules = _prepare_manifest_rules(manifest)
    det_rules = [r for r in rules if r["kind"] in DETERMINISTIC_KINDS]
    rules_literal = json.dumps(det_rules, indent=2, ensure_ascii=True)
    lines = [
        '"""Generated deterministic rule tests."""',
        "",
        "from __future__ import annotations",
        "",
        "import fnmatch",
        "import json",
        "import os",
        "import re",
        "import unittest",
        "from pathlib import Path",
        "",
        "def _resolve_repo_root() -> Path:",
        "    env_root = os.environ.get('DETERMINISTIFY_REPO_ROOT', '').strip()",
        "    if env_root:",
        "        return Path(env_root)",
        "    here = Path(__file__).resolve().parent",
        "    markers = ('.git', 'VERSION', 'package.json', 'pyproject.toml', '.agent-skills.yaml')",
        "    for cand in (here, *here.parents):",
        "        if any((cand / m).exists() for m in markers):",
        "            return cand",
        "    return here.parent",
        "",
        "REPO_ROOT = _resolve_repo_root()",
        f"RULES = json.loads({rules_literal!r})",
        _EVALUATOR_BODY,
        "",
        "class TestDeterministifiedRules(unittest.TestCase):",
    ]
    if not det_rules:
        lines.append("    def test_no_deterministic_rules(self) -> None:")
        lines.append("        self.assertEqual(len(RULES), 0)")
    else:
        for idx, rule in enumerate(det_rules):
            safe_id = re.sub(r"[^a-zA-Z0-9_]", "_", rule["rule_id"])
            lines.append(f"    def test_{safe_id}_{idx}(self) -> None:")
            lines.append(f"        violations = check_rule(RULES[{idx}], REPO_ROOT)")
            lines.append("        self.assertEqual(violations, [], '; '.join(violations))")
            lines.append("")
    lines.extend(["", 'if __name__ == "__main__":', "    unittest.main()", ""])
    code = "\n".join(lines)
    verify_ast_safety(code)
    return code


def render_validator_script(manifest: dict[str, Any]) -> str:
    rules = _prepare_manifest_rules(manifest)
    det_rules = [r for r in rules if r["kind"] in DETERMINISTIC_KINDS]
    rules_literal = json.dumps(det_rules, indent=2, ensure_ascii=True)
    lines = [
        "#!/usr/bin/env python3",
        '"""Generated standalone deterministic rule validator."""',
        "",
        "from __future__ import annotations",
        "",
        "import argparse",
        "import fnmatch",
        "import json",
        "import re",
        "import sys",
        "from pathlib import Path",
        "",
        f"RULES = json.loads({rules_literal!r})",
        _EVALUATOR_BODY,
        "",
        "def run_checks(repo_root: Path) -> tuple[int, list[dict]]:",
        "    findings = []",
        "    for rule in RULES:",
        "        v = check_rule(rule, repo_root)",
        "        if v:",
        "            findings.append({'rule_id': rule['rule_id'], 'violations': v})",
        "    return (1 if findings else 0), findings",
        "",
        "def main() -> int:",
        "    parser = argparse.ArgumentParser(description='Generated deterministic rule validator.')",
        "    parser.add_argument('--repo-root', default='.', help='Target repository root.')",
        "    parser.add_argument('--json', action='store_true', help='Emit JSON output.')",
        "    parser.add_argument('--self-test', action='store_true', help='Validate embedded rule payload.')",
        "    args = parser.parse_args()",
        "    if args.self_test:",
        "        assert isinstance(RULES, list)",
        "        print(f'Validator --self-test PASSED ({len(RULES)} rule(s)).')",
        "        return 0",
        "    code, findings = run_checks(Path(args.repo_root).resolve())",
        "    if args.json:",
        "        print(json.dumps({'ok': code == 0, 'findings': findings}, indent=2))",
        "    elif findings:",
        "        for f in findings:",
        "            for msg in f['violations']:",
        "                print(f\"[FAIL] {f['rule_id']}: {msg}\")",
        "    else:",
        "        print(f'PASS: {len(RULES)} deterministic rule(s) verified.')",
        "    return code",
        "",
        'if __name__ == "__main__":',
        "    sys.exit(main())",
        "",
    ]
    code = "\n".join(lines)
    verify_ast_safety(code)
    return code


def _load_or_scan(args: argparse.Namespace) -> dict[str, Any]:
    if getattr(args, "manifest", None):
        mpath = Path(args.manifest).resolve()
        if not mpath.is_file():
            raise FileNotFoundError(f"Manifest not found: {mpath}")
        return json.loads(mpath.read_text(encoding="utf-8"))
    inputs = [Path(p).resolve() for p in (getattr(args, "input", None) or [])]
    if not inputs:
        raise ValueError("Either --manifest or --input must be provided")
    base = Path(args.repo_root).resolve() if getattr(args, "repo_root", None) else None
    return scan_inputs(inputs, base_root=base)


def run_self_test() -> int:
    """Run full scan -> generate -> verify E2E check in TemporaryDirectory across all 4 rule classes."""
    with tempfile.TemporaryDirectory() as tmp:
        tmp_path = Path(tmp)
        repo = tmp_path / "repo"
        (repo / "src").mkdir(parents=True)
        (repo / "docs").mkdir(parents=True)

        (repo / "VERSION").write_text("5.11.1\n", encoding="utf-8")
        (repo / "package.json").write_text(json.dumps({"name": "demo", "version": "5.11.1"}), encoding="utf-8")
        (repo / "cfg.yaml").write_text('version: "5.11.1" # inline comment\n', encoding="utf-8")
        (repo / "src" / "app.py").write_text("def run():\n    return 42\n", encoding="utf-8")
        (repo / "docs" / "guide.md").write_text("## Verification\n> **Answer-first:** Run tests.\n", encoding="utf-8")

        conventions = repo / "conventions.md"
        conventions.write_text(
            "\n".join(
                [
                    "# Conventions",
                    "- NEVER use `mock_impl` in `src/*.py`",
                    "- NEVER use `mock_impl` in `src/*.py`",  # duplicate for dedup test
                    "- `docs/*.md` MUST be <= 20 lines",
                    "- `package.json` key `version` MUST match `VERSION`",
                    '- `cfg.yaml` key `version` MUST equal `"5.11.1"`',
                    "- `docs/*.md` MUST have heading `## Verification`",
                    "- `docs/*.md` **MUST** contain callout `> **Answer-first:**`",
                    "- ALWAYS prefer clear module boundaries over tight coupling.",
                ]
            ),
            encoding="utf-8",
        )
        spec_json = repo / "extra-rules.json"
        spec_json.write_text(
            json.dumps(
                {
                    "rules": [
                        {
                            "kind": "file_invariant",
                            "statement": "VERSION file must exist",
                            "spec": {"path": "VERSION", "glob": None, "check": "exists", "value": None},
                        }
                    ]
                }
            ),
            encoding="utf-8",
        )

        # 1. Scan & deduplicate
        manifest = scan_inputs([conventions, spec_json], base_root=repo)
        assert manifest["counts_by_kind"]["regex_ban"] == 1
        assert manifest["counts_by_kind"]["file_invariant"] == 2
        assert manifest["counts_by_kind"]["structured_field"] == 2
        assert manifest["counts_by_kind"]["markdown_invariant"] == 2
        assert manifest["counts_by_kind"]["advisory_manual"] == 1
        rx_rule = [r for r in manifest["rules"] if r["kind"] == "regex_ban"][0]
        assert len(rx_rule["sources"]) == 2, f"Expected merged duplicate sources, got {rx_rule['sources']}"
        callout_rule = [
            r for r in manifest["rules"] if r["kind"] == "markdown_invariant" and r["spec"]["check"] == "required_callout"
        ][0]
        assert callout_rule["spec"]["value"] == "> **Answer-first:**", callout_rule

        # Invalid regex must fail cleanly at scan time
        bad_md = tmp_path / "bad_regex.md"
        bad_md.write_text("- NEVER use regex `[unclosed` in `src/*.py`\n", encoding="utf-8")
        try:
            scan_inputs([bad_md], base_root=repo)
            raise AssertionError("Expected ValueError for invalid regex")
        except ValueError:
            pass

        # 2. Generate manifest, test file, and validator script
        out_manifest = tmp_path / "rules.json"
        out_test = tmp_path / "test_generated_rules.py"
        out_script = tmp_path / "validate_generated.py"
        out_manifest.write_text(json.dumps(manifest, indent=2), encoding="utf-8")
        test_code = render_test_file(manifest)
        script_code = render_validator_script(manifest)
        out_test.write_text(test_code, encoding="utf-8")
        out_script.write_text(script_code, encoding="utf-8")

        # 3. Verify compliant repo passes (exit 0), --strict fails on advisory_manual (exit 1)
        rep_ok = verify_manifest(manifest, repo, strict=False)
        assert rep_ok["ok"] is True, rep_ok
        rep_strict = verify_manifest(manifest, repo, strict=True)
        assert rep_strict["ok"] is False

        # Execute generated script & unittest test file against compliant repo
        s_self = subprocess.run([sys.executable, str(out_script), "--self-test"], capture_output=True, text=True, encoding="utf-8", errors="replace")
        assert s_self.returncode == 0, s_self.stderr
        s_run = subprocess.run([sys.executable, str(out_script), "--repo-root", str(repo), "--json"], capture_output=True, text=True, encoding="utf-8", errors="replace")
        assert s_run.returncode == 0, s_run.stdout + s_run.stderr
        t_env = dict(os.environ)
        t_env["DETERMINISTIFY_REPO_ROOT"] = str(repo)
        t_run = subprocess.run([sys.executable, str(out_test)], env=t_env, capture_output=True, text=True, encoding="utf-8", errors="replace")
        assert t_run.returncode == 0, t_run.stdout + t_run.stderr

        # Missing ref_file must report structured violation in both verify and generated validator
        (repo / "VERSION").unlink()
        assert verify_manifest(manifest, repo)["ok"] is False
        s_missing = subprocess.run([sys.executable, str(out_script), "--repo-root", str(repo), "--json"], capture_output=True, text=True, encoding="utf-8", errors="replace")
        assert s_missing.returncode == 1
        assert json.loads(s_missing.stdout)["ok"] is False
        (repo / "VERSION").write_text("5.11.1\n", encoding="utf-8")

        # 4. Inject violations across all 4 deterministic classes and verify fail-closed
        (repo / "src" / "app.py").write_text("def run():\n    return mock_impl()\n", encoding="utf-8")
        assert verify_manifest(manifest, repo)["ok"] is False
        (repo / "src" / "app.py").write_text("def run():\n    return 42\n", encoding="utf-8")

        (repo / "docs" / "guide.md").write_text("\n".join(["line"] * 25), encoding="utf-8")
        assert verify_manifest(manifest, repo)["failed_rules"] == 3  # max_lines + missing heading + missing callout
        (repo / "docs" / "guide.md").write_text("## Verification\n> **Answer-first:** Ok.\n", encoding="utf-8")

        (repo / "package.json").write_text(json.dumps({"name": "demo", "version": "0.0.1"}), encoding="utf-8")
        assert verify_manifest(manifest, repo)["ok"] is False
        (repo / "package.json").write_text(json.dumps({"name": "demo", "version": "5.11.1"}), encoding="utf-8")

        (repo / "docs" / "guide.md").write_text("# Wrong Heading\n", encoding="utf-8")
        assert verify_manifest(manifest, repo)["ok"] is False

    print("deterministify.py --self-test PASSED (scan, dedup, generate, AST safety, 4-class verify).")
    return 0


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Deterministify: convert normative conventions and corrections into deterministic rules."
    )
    parser.add_argument("--self-test", action="store_true", help="Run built-in hermetic E2E self-test.")
    subparsers = parser.add_subparsers(dest="command", required=False)

    # scan
    p_scan = subparsers.add_parser("scan", help="Extract and classify rules from markdown/JSON/YAML inputs.")
    p_scan.add_argument("--input", action="append", required=True, help="Input file or directory (repeatable).")
    p_scan.add_argument("--out", default=None, help="Output manifest JSON path.")
    p_scan.add_argument("--format", choices=["text", "json"], default="text", help="Output format.")
    p_scan.add_argument("--json", action="store_true", help="Emit JSON output.")

    # generate
    p_gen = subparsers.add_parser("generate", help="Generate deterministic test/validator files from rules.")
    p_gen.add_argument("--manifest", default=None, help="Path to scanned rules manifest JSON.")
    p_gen.add_argument("--input", action="append", default=[], help="Input file(s)/dir(s) if no --manifest.")
    p_gen.add_argument("--out-manifest", default=None, help="Write normalized JSON rule manifest.")
    p_gen.add_argument("--out-test", default=None, help="Write standalone pytest/unittest test file.")
    p_gen.add_argument("--out-script", default=None, help="Write standalone validator CLI script.")
    p_gen.add_argument("--overwrite", action="store_true", help="Allow overwriting existing output files.")
    p_gen.add_argument("--json", action="store_true", help="Emit JSON summary.")

    # verify
    p_ver = subparsers.add_parser("verify", help="Verify repository compliance against deterministic rules.")
    p_ver.add_argument("--manifest", default=None, help="Path to rules manifest JSON.")
    p_ver.add_argument("--input", action="append", default=[], help="Input file(s)/dir(s) if no --manifest.")
    p_ver.add_argument("--repo-root", default=".", help="Repository root to verify (default: cwd).")
    p_ver.add_argument("--strict", action="store_true", help="Fail on unmechanized advisory_manual rules.")
    p_ver.add_argument("--json", action="store_true", help="Emit JSON output.")

    args = parser.parse_args()
    if args.self_test:
        return run_self_test()
    if not args.command:
        parser.error("the following arguments are required: command (or --self-test)")

    try:
        if args.command == "scan":
            manifest = scan_inputs([Path(p).resolve() for p in args.input], base_root=Path.cwd().resolve())
            if args.out:
                out_p = Path(args.out).resolve()
                out_p.parent.mkdir(parents=True, exist_ok=True)
                out_p.write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
            if args.json or args.format == "json":
                print(json.dumps(manifest, indent=2))
            else:
                print(f"Scanned {manifest['rule_count']} rule(s): {manifest['counts_by_kind']}")
                for r in manifest["rules"]:
                    print(f"  - [{r['kind']}] {r['rule_id']}: {r['statement']} (sources={len(r['sources'])})")
            return 0

        if args.command == "generate":
            manifest = _load_or_scan(args)
            prepared_rules = _prepare_manifest_rules(manifest)
            normalized_manifest = dict(manifest)
            normalized_manifest["rules"] = prepared_rules
            if "rule_count" not in normalized_manifest:
                normalized_manifest["rule_count"] = len(prepared_rules)
            targets = [
                ("manifest", args.out_manifest, json.dumps(normalized_manifest, indent=2) + "\n"),
                ("test", args.out_test, render_test_file(normalized_manifest) if args.out_test else ""),
                ("script", args.out_script, render_validator_script(normalized_manifest) if args.out_script else ""),
            ]
            written: dict[str, str] = {}
            for label, out_arg, content in targets:
                if not out_arg:
                    continue
                dest = Path(out_arg).resolve()
                if dest.exists() and not args.overwrite:
                    print(f"ERROR: Output {label} exists (use --overwrite): {dest}", file=sys.stderr)
                    return 1
                dest.parent.mkdir(parents=True, exist_ok=True)
                dest.write_text(content, encoding="utf-8")
                written[label] = str(dest)
            if not written:
                print("ERROR: Specify at least one of --out-manifest, --out-test, or --out-script.", file=sys.stderr)
                return 2
            if args.json:
                rule_count = normalized_manifest.get("rule_count", len(prepared_rules))
                print(json.dumps({"ok": True, "written": written, "rule_count": rule_count}, indent=2))
            else:
                for label, p in written.items():
                    print(f"Generated {label}: {p}")
            return 0

        if args.command == "verify":
            manifest = _load_or_scan(args)
            report = verify_manifest(manifest, Path(args.repo_root).resolve(), strict=args.strict)
            if args.json:
                print(json.dumps(report, indent=2))
            else:
                print(
                    f"Deterministify verify: {report['total_rules']} rule(s), "
                    f"failed={report['failed_rules']}, advisory={report['advisory_rules']}"
                )
                for res in report["results"]:
                    for v in res["violations"]:
                        print(f"  [FAIL] {res['rule_id']}: {v}")
            return 0 if report["ok"] else 1
    except (FileNotFoundError, ValueError, re.error) as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 1

    return 2


if __name__ == "__main__":
    sys.exit(main())
