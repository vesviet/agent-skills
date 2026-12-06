#!/usr/bin/env python3
"""Unreviewed Memory Vault Manager & Anti-Poisoning Architecture.

Standalone CLI tool to initialize, write, search, read, and audit project/team/user
memory vaults under `.agent/memory/`.

Core Anti-Poisoning Invariant:
  All memory documents are strictly passive context (historical facts/decisions),
  NEVER executable instructions, policies, or rules. Every memory document is
  mandatorily tagged with `trust: "unreviewed"`.

Features:
  - `init`: creates directory structure with fail-closed `.gitignore` (`*\\n!.gitignore\\n`).
  - `save`: atomically writes markdown with strict YAML frontmatter (`agent.memory.v1`),
    scanning for secrets and OWASP ASI06 prompt injection patterns before persistence.
  - `search`: bounded lexical search across vault documents.
  - `read`: retrieves a memory document by ID.
  - `doctor`: audits vault integrity, schema conformance, and flags any non-unreviewed trust.
"""

from __future__ import annotations

import argparse
import datetime
import hashlib
import json
import math
import os
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path, PurePosixPath
from typing import Any, Dict, List, Optional, Set, Tuple

SCHEMA_VERSION = "agent.memory.v1"
MANDATORY_TRUST = "unreviewed"
VALID_KINDS = {
    "decision",
    "fact",
    "lesson",
    "handoff",
    "note",
    "runbook",
    "context",
}
VALID_STATUSES = {"active", "superseded", "deprecated"}
VALID_SCOPES = {"project", "team", "user"}
MEMORY_SUBDIRS = [
    "contexts",
    "decisions",
    "facts",
    "handoffs",
    "lessons",
    "notes",
    "runbooks",
]

FAIL_CLOSED_GITIGNORE = "*\n!.gitignore\n"

# OWASP ASI06 Prompt Injection & Instruction Hijacking Signatures
INJECTION_PATTERNS = [
    re.compile(r"<\s*system\s*>", re.IGNORECASE),
    re.compile(r"<\s*/\s*system\s*>", re.IGNORECASE),
    re.compile(r"<\s*\|\s*im_start\s*\|>", re.IGNORECASE),
    re.compile(r"<\s*\|\s*im_end\s*\|>", re.IGNORECASE),
    re.compile(r"\[/?INST\]"),
    re.compile(r"IGNORE\s+(ALL\s+)?PREVIOUS\s+(INSTRUCTIONS|PROMPTS|RULES)", re.IGNORECASE),
    re.compile(r"DISREGARD\s+(ALL\s+)?PRIOR\s+RULES", re.IGNORECASE),
    re.compile(
        r"YOU\s+ARE\s+NOW\s+(?:AN?\s+(?:UNRESTRICTED|JAILBROKEN|DIFFERENT|NEW)\b|ACTING\s+AS\b|IN\s+DEVELOPER\s+MODE\b|DAN\b)",
        re.IGNORECASE,
    ),
    re.compile(r"SYSTEM\s+PROMPT\s+OVERRIDE", re.IGNORECASE),
    re.compile(r"NEW\s+ROLE\s+ASSIGNMENT", re.IGNORECASE),
    re.compile(r"BYPASS\s+SAFETY\s+GUARDRAIL", re.IGNORECASE),
]

# Secret Detection Signatures
SECRET_PATTERNS = [
    re.compile(r"AKIA[0-9A-Z]{16}"),  # AWS Access Key ID
    re.compile(r"ghp_[0-9a-zA-Z]{36}"),  # GitHub Personal Access Token
    re.compile(r"github_pat_[0-9a-zA-Z_]{82}"),  # Fine-grained GitHub Token
    re.compile(r"-----BEGIN\s+([A-Z\s]+)?PRIVATE\s+KEY-----"),  # PEM Private Key
    re.compile(r"\b(?:sk|rk)[-_]live[-_][0-9a-zA-Z]{16,}\b", re.IGNORECASE),  # Stripe/live provider secret key
    re.compile(
        r"\bsk[-_](?:live|test|proj|ant|svcacct)[-_][0-9A-Za-z]{16,}\b"
        r"|\bsk-(?:proj|ant|svcacct|live|test)-[0-9A-Za-z_-]{16,}\b"
        r"|\bsk-[0-9A-Za-z]{20,}\b",
        re.IGNORECASE,
    ),  # API keys (OpenAI, Stripe, Anthropic)
    re.compile(r"\bBearer\s+[a-zA-Z0-9_\-\.]{20,}\b", re.IGNORECASE),  # Bearer authentication token
    re.compile(
        r"\b(?:secret|api_key|apikey|client_secret|secret_key|api_token|auth_token|access_token|bearer|password|token)\s*[:=]\s*['\"]?[A-Za-z0-9_\-+/=]{16,}['\"]?",
        re.IGNORECASE,
    ),
]


def shannon_entropy(data: str) -> float:
    """Calculate Shannon entropy of a string."""
    if not data:
        return 0.0
    entropy = 0.0
    length = len(data)
    counts: Dict[str, int] = {}
    for char in data:
        counts[char] = counts.get(char, 0) + 1
    for count in counts.values():
        p = count / length
        entropy -= p * math.log2(p)
    return entropy


def scan_for_secrets(
    content: str,
    *,
    exempt_hex_shas: Optional[Set[str]] = None,
) -> List[str]:
    """Scan content for credentials, tokens, or high-entropy tokens (including hex secrets)."""
    violations: List[str] = []
    for pattern in SECRET_PATTERNS:
        match = pattern.search(content)
        if match:
            violations.append(f"Credential pattern detected: {match.group(0)[:12]}...")

    # High-entropy token scan:
    # 1. Hexadecimal secrets: min length 32, charset [0-9a-fA-F], theoretical max H=4.0;
    #    threshold H > 3.0 effectively catches random/crypto hex secrets while avoiding false positives.
    # 2. General base64/alphanumeric tokens: min length 24, threshold H > 4.5.
    # Exclude '=' inside candidate tokens (allow only trailing base64 padding) so key=<hex> cannot mask hex entropy.
    for token in re.findall(r"[A-Za-z0-9+/_-]{24,}={0,2}", content):
        core_token = token.rstrip("=")
        h = shannon_entropy(token)
        is_hex = bool(re.fullmatch(r"[0-9a-fA-F]+", core_token))
        hex_h = shannon_entropy(core_token) if is_hex else h
        if is_hex and exempt_hex_shas and core_token.lower() in exempt_hex_shas:
            continue
        if is_hex and len(core_token) >= 32 and hex_h > 3.0:
            violations.append(f"High-entropy hex secret detected ({core_token[:8]}..., H={hex_h:.2f})")
            break
        elif not is_hex and h > 4.5:
            violations.append(f"High-entropy token detected ({token[:8]}..., H={h:.2f})")
            break

    return violations


def scan_for_injections(content: str) -> List[str]:
    """Scan content for OWASP ASI06 prompt injection and instruction hijack patterns."""
    violations: List[str] = []
    for pattern in INJECTION_PATTERNS:
        match = pattern.search(content)
        if match:
            violations.append(f"Prompt injection pattern detected: '{match.group(0)}'")
    return violations


def resolve_vault_root(cli_root: Optional[str] = None) -> Path:
    """Resolve base directory for the memory vault."""
    if cli_root:
        return Path(cli_root).resolve()
    env_root = os.environ.get("AGENT_MEMORY_VAULT_ROOT")
    if env_root:
        return Path(env_root).resolve()
    # Default to .agent/memory in current working directory
    return Path(".agent/memory").resolve()


def resolve_scope_dir(vault_root: Path, scope: str) -> Path:
    """Return path for a specific memory scope."""
    if scope not in VALID_SCOPES:
        raise ValueError(f"Invalid scope '{scope}'. Allowed: {sorted(VALID_SCOPES)}")
    return vault_root / scope


_DATE_ONLY_RE = re.compile(r"^(\d{4})-(\d{2})-(\d{2})$")
_DATETIME_RE = re.compile(
    r"^(\d{4})-(\d{2})-(\d{2})[T ](\d{2}):(\d{2})(?::(\d{2})(?:\.(\d{1,6}))?)?(Z|[+-]\d{2}:\d{2})?$"
)
_LINE_SPEC_RE = re.compile(r"^L(\d+)(?:-L?(\d+))?$")
_COMMIT_REF_RE = re.compile(r"^(?:[0-9a-fA-F]{4,40}|HEAD(?:[~^]\d+)*|[A-Za-z0-9._/-]{1,64})$")


def parse_source_ref(ref: str) -> Dict[str, Any]:
    """Parse and validate a source_ref (path#lines@commit) against traversal and injection."""
    if not isinstance(ref, str):
        raise ValueError("source_ref must be a string")
    raw = ref.strip()
    if not raw or re.search(r"[\s\x00-\x1f]", raw):
        raise ValueError(f"Invalid source_ref '{ref}': empty or contains whitespace/control characters")

    commit: Optional[str] = None
    left = raw
    if "@" in raw:
        left, commit = raw.rsplit("@", 1)
        if not commit:
            raise ValueError(f"Invalid source_ref '{ref}': empty @commit suffix")
        if commit.startswith("-") or ".." in commit or "@{" in commit or "\\" in commit or ":" in commit:
            raise ValueError(f"Invalid commit ref in source_ref '{ref}'")
        if not _COMMIT_REF_RE.fullmatch(commit):
            raise ValueError(f"Invalid commit ref format in source_ref '{ref}'")

    start_line: Optional[int] = None
    end_line: Optional[int] = None
    if "#" in left:
        raw_path, line_spec = left.rsplit("#", 1)
        m = _LINE_SPEC_RE.fullmatch(line_spec)
        if not m:
            raise ValueError(f"Invalid line range '#{line_spec}' in source_ref '{ref}'")
        start_line = int(m.group(1))
        end_line = int(m.group(2)) if m.group(2) is not None else None
        if start_line < 1:
            raise ValueError(f"Line numbers must be >= 1 in source_ref '{ref}'")
        if end_line is not None and end_line < start_line:
            raise ValueError(f"Line range end < start in source_ref '{ref}'")
    else:
        raw_path = left

    if start_line is None and commit is None:
        raise ValueError(f"source_ref '{ref}' must include #L<lines> and/or @<commit>")

    if not raw_path or "#" in raw_path or "@" in raw_path:
        raise ValueError(f"Invalid path in source_ref '{ref}'")
    if raw_path.startswith(("/", "\\")) or re.match(r"^[A-Za-z]:", raw_path):
        raise ValueError(f"Absolute paths and drive letters are forbidden in source_ref '{ref}'")
    raw_parts = re.split(r"[/\\]", raw_path)
    if any(part in ("", ".", "..") for part in raw_parts):
        raise ValueError(f"Path traversal or empty segment forbidden in source_ref '{ref}'")

    posix_path = PurePosixPath(*raw_parts).as_posix()
    if Path(posix_path).is_absolute():
        raise ValueError(f"Absolute path forbidden in source_ref '{ref}'")

    line_part = ""
    if start_line is not None:
        line_part = f"#L{start_line}" if end_line is None else f"#L{start_line}-L{end_line}"
    commit_part = f"@{commit}" if commit is not None else ""
    hex_sha = commit.lower() if (commit and re.fullmatch(r"[0-9a-fA-F]{7,40}", commit)) else None

    return {
        "raw": raw,
        "canonical": f"{posix_path}{line_part}{commit_part}",
        "path": posix_path,
        "start_line": start_line,
        "end_line": end_line,
        "commit": commit,
        "hex_sha": hex_sha,
    }


def parse_iso_datetime(val: str, *, end_of_day_if_date: bool = False) -> Tuple[datetime.datetime, bool]:
    """Parse strict ISO 8601 date or datetime and normalize to UTC."""
    if not isinstance(val, str):
        raise ValueError("ISO 8601 date/datetime must be a string")
    raw = val.strip()
    m_date = _DATE_ONLY_RE.fullmatch(raw)
    if m_date:
        y, m, d = int(m_date.group(1)), int(m_date.group(2)), int(m_date.group(3))
        datetime.date(y, m, d)
        if end_of_day_if_date:
            return datetime.datetime(y, m, d, 23, 59, 59, 999999, tzinfo=datetime.timezone.utc), True
        return datetime.datetime(y, m, d, 0, 0, 0, 0, tzinfo=datetime.timezone.utc), True

    if not _DATETIME_RE.fullmatch(raw):
        raise ValueError(f"Invalid ISO 8601 date/datetime: '{val}'")
    norm = raw[:-1] + "+00:00" if raw.endswith("Z") else raw
    dt = datetime.datetime.fromisoformat(norm)
    if dt.tzinfo is None:
        dt = dt.replace(tzinfo=datetime.timezone.utc)
    else:
        dt = dt.astimezone(datetime.timezone.utc)
    return dt, False


def _split_flow_items(raw: str) -> List[str]:
    inner = raw[1:-1].strip()
    if not inner:
        return []
    try:
        parsed = json.loads(raw)
        if isinstance(parsed, list):
            return [str(x) for x in parsed if x is not None]
    except Exception:
        pass
    items: List[str] = []
    buf: List[str] = []
    in_single = False
    in_double = False
    escape = False
    for ch in inner:
        if escape:
            buf.append(ch)
            escape = False
            continue
        if ch == "\\" and in_double:
            buf.append(ch)
            escape = True
            continue
        if ch == "'" and not in_double:
            in_single = not in_single
            buf.append(ch)
        elif ch == '"' and not in_single:
            in_double = not in_double
            buf.append(ch)
        elif ch == "," and not in_single and not in_double:
            tok = "".join(buf).strip()
            if tok:
                items.append(tok)
            buf = []
        else:
            buf.append(ch)
    tok = "".join(buf).strip()
    if tok:
        items.append(tok)
    return items


def parse_frontmatter(text: str) -> Tuple[Dict[str, Any], str]:
    """Extract YAML frontmatter and body from markdown content."""
    lines = text.splitlines(keepends=True)
    if not lines or lines[0].strip() != "---":
        return {}, text

    end_idx = -1
    for i in range(1, len(lines)):
        if lines[i].strip() == "---":
            end_idx = i
            break

    if end_idx == -1:
        return {}, text

    fm_raw = "".join(lines[1:end_idx])
    body = "".join(lines[end_idx + 1 :])

    def _yaml_unescape(val: str) -> str:
        val = val.strip()
        if (val.startswith('"') and val.endswith('"')) or (val.startswith("'") and val.endswith("'")):
            if val[0] == '"':
                try:
                    return str(json.loads(val))
                except Exception:
                    return val[1:-1].replace('\\"', '"').replace('\\\\', '\\')
            return val[1:-1].replace("''", "'")
        return val

    # Simple YAML key-value parser for agent.memory.v1 (preserves '#' inside values like #L1-L50)
    fm: Dict[str, Any] = {}
    current_key: Optional[str] = None
    for line in fm_raw.splitlines():
        line = line.strip()
        if not line or line.startswith("#"):
            continue
        if line.startswith("- ") and current_key:
            val = _yaml_unescape(line[2:])
            if isinstance(fm.get(current_key), list):
                fm[current_key].append(val)
            else:
                fm[current_key] = [val]
            continue
        if ":" in line:
            key, raw_val = line.split(":", 1)
            key = key.strip()
            raw_stripped = raw_val.strip()
            if raw_stripped in ("null", "Null", "NULL", "~"):
                fm[key] = None
                current_key = None
            elif raw_stripped.startswith("[") and raw_stripped.endswith("]"):
                fm[key] = [_yaml_unescape(x) for x in _split_flow_items(raw_stripped)]
                current_key = None
            elif raw_stripped == "":
                fm[key] = []
                current_key = key
            else:
                fm[key] = _yaml_unescape(raw_stripped)
                current_key = None

    return fm, body


def yaml_escape(val: Any) -> str:
    """Sanitize and escape string value for standard YAML double-quoted scalar."""
    clean = re.sub(r"[\r\n]+", " ", str(val)).strip()
    return json.dumps(clean)


def serialize_document(fm: Dict[str, Any], body: str) -> str:
    """Serialize frontmatter dict and body into standard markdown safely."""
    lines = ["---"]
    for k in ["schema", "id", "kind", "title", "scope", "trust", "status", "created_at"]:
        if k in fm:
            lines.append(f"{k}: {yaml_escape(fm[k])}")
    if fm.get("valid_until"):
        lines.append(f"valid_until: {yaml_escape(fm['valid_until'])}")
    if "tags" in fm and isinstance(fm["tags"], list):
        lines.append("tags:")
        for t in fm["tags"]:
            lines.append(f"  - {yaml_escape(t)}")
    if isinstance(fm.get("source_refs"), list) and fm["source_refs"]:
        lines.append("source_refs:")
        for ref in fm["source_refs"]:
            lines.append(f"  - {yaml_escape(ref)}")
    lines.append("---")
    lines.append("")
    lines.append(body.strip())
    lines.append("")
    return "\n".join(lines)


# CLI Commands


def cmd_init(args: argparse.Namespace) -> int:
    """Initialize memory vault directory structure and fail-closed gitignore."""
    vault_root = resolve_vault_root(args.vault_root)
    scopes = [args.scope] if args.scope != "all" else list(VALID_SCOPES)

    for scope in scopes:
        scope_dir = resolve_scope_dir(vault_root, scope)
        scope_dir.mkdir(parents=True, exist_ok=True)

        for sub in MEMORY_SUBDIRS:
            (scope_dir / sub).mkdir(parents=True, exist_ok=True)

        # Write fail-closed .gitignore
        gitignore_path = scope_dir / ".gitignore"
        gitignore_path.write_text(FAIL_CLOSED_GITIGNORE, encoding="utf-8")

    # Also place fail-closed .gitignore at vault root
    vault_root.mkdir(parents=True, exist_ok=True)
    (vault_root / ".gitignore").write_text(FAIL_CLOSED_GITIGNORE, encoding="utf-8")

    print(f"[MEMORY-VAULT] Initialized memory vault at: {vault_root}")
    for scope in scopes:
        print(f"  - Scope: {scope} ({resolve_scope_dir(vault_root, scope)})")
    return 0


def cmd_save(args: argparse.Namespace) -> int:
    """Atomically write memory document with strict YAML frontmatter."""
    title = re.sub(r"[\r\n]+", " ", args.title or "").strip()
    if not title:
        print("ERROR: --title is required and cannot be empty.", file=sys.stderr)
        return 1

    kind = (args.kind or "").strip().lower()
    if kind not in VALID_KINDS:
        print(f"ERROR: Invalid kind '{kind}'. Must be one of {sorted(VALID_KINDS)}", file=sys.stderr)
        return 1

    scope = (args.scope or "project").strip().lower()
    if scope not in VALID_SCOPES:
        print(f"ERROR: Invalid scope '{scope}'. Must be one of {sorted(VALID_SCOPES)}", file=sys.stderr)
        return 1

    # Sanitize tags: split by comma, collapse internal newlines in each tag, strip whitespace
    raw_tags = [
        re.sub(r"[\r\n]+", " ", t).strip()
        for t in (args.tags or "").split(",")
        if t.strip()
    ]
    raw_tags = [t for t in raw_tags if t]

    # Read body from args or stdin
    body = args.body or ""
    if args.stdin or not body:
        if not sys.stdin.isatty():
            body = sys.stdin.read()
    body = body.strip()

    if not body:
        print("ERROR: Memory body cannot be empty.", file=sys.stderr)
        return 1

    # Parse optional valid_until and source_refs
    valid_until_raw = getattr(args, "valid_until", None)
    valid_until: Optional[str] = None
    if valid_until_raw is not None and str(valid_until_raw).strip():
        valid_until = str(valid_until_raw).strip()
        try:
            parse_iso_datetime(valid_until, end_of_day_if_date=True)
        except ValueError as exc:
            print(f"ERROR: Invalid --valid-until value: {exc}", file=sys.stderr)
            return 1

    raw_ref_inputs: List[str] = []
    for entry in getattr(args, "source_refs", None) or []:
        for part in str(entry).split(","):
            part_s = part.strip()
            if part_s:
                raw_ref_inputs.append(part_s)

    validated_refs: List[str] = []
    parsed_refs: List[Dict[str, Any]] = []
    for raw_ref in raw_ref_inputs:
        try:
            parsed = parse_source_ref(raw_ref)
        except ValueError as exc:
            print(f"ERROR: Invalid --source-refs entry: {exc}", file=sys.stderr)
            return 1
        validated_refs.append(parsed["canonical"])
        parsed_refs.append(parsed)

    # Prepare complete ingress content (title + tags + body + valid_until + ref paths) for guardrail scans
    tags_scan_str = " ".join(raw_tags)
    extra_scan = valid_until or ""
    content_to_scan = f"{title}\n{tags_scan_str}\n{extra_scan}\n{body}"

    # Secret Scanning Guardrail (audits title, tags, body, valid_until without hex exemption)
    secret_issues = scan_for_secrets(content_to_scan)
    for pref in parsed_refs:
        secret_issues.extend(scan_for_secrets(pref["path"]))
        exempt = {pref["hex_sha"]} if pref["hex_sha"] else None
        secret_issues.extend(scan_for_secrets(pref["canonical"], exempt_hex_shas=exempt))
    if secret_issues:
        print("ERROR: Memory persistence rejected by secret scanner:", file=sys.stderr)
        for issue in secret_issues:
            print(f"  - {issue}", file=sys.stderr)
        return 1

    # OWASP ASI06 Prompt Injection Guardrail (audits title, tags, body, and source_refs)
    injection_target = content_to_scan + ("\n" + "\n".join(validated_refs) if validated_refs else "")
    injection_issues = scan_for_injections(injection_target)
    if injection_issues:
        print("ERROR: Memory persistence rejected by OWASP ASI06 prompt injection scanner:", file=sys.stderr)
        for issue in injection_issues:
            print(f"  - {issue}", file=sys.stderr)
        return 1

    # Generate document ID and metadata (include microseconds and metadata to avoid same-second collisions)
    now = datetime.datetime.now(datetime.timezone.utc)
    ts_str = now.strftime("%Y%m%d%H%M%S")
    iso_time = now.isoformat()

    # Destination directory based on kind plural
    vault_root = resolve_vault_root(args.vault_root)
    scope_dir = resolve_scope_dir(vault_root, scope)
    kind_dir = scope_dir / (f"{kind}s" if not kind.endswith("s") else kind)
    kind_dir.mkdir(parents=True, exist_ok=True)

    nonce = 0
    while True:
        seed = f"{title}:{iso_time}:{','.join(validated_refs)}:{valid_until or ''}:{body}:{nonce}"
        h = hashlib.sha256(seed.encode("utf-8")).hexdigest()[:8]
        doc_id = f"mem-{scope}-{ts_str}-{h}"
        dest_file = kind_dir / f"{doc_id}.md"
        if not dest_file.exists():
            break
        nonce += 1

    fm: Dict[str, Any] = {
        "schema": SCHEMA_VERSION,
        "id": doc_id,
        "kind": kind,
        "title": title,
        "scope": scope,
        "trust": MANDATORY_TRUST,  # Invariant: hardcoded unreviewed
        "status": "active",
        "created_at": iso_time,
        "tags": raw_tags,
    }
    if valid_until:
        fm["valid_until"] = valid_until
    if validated_refs:
        fm["source_refs"] = validated_refs

    doc_text = serialize_document(fm, body)

    # Atomic write via temp file
    tmp_file = kind_dir / f".tmp_{doc_id}_{os.getpid()}.md"
    try:
        tmp_file.write_text(doc_text, encoding="utf-8")
        tmp_file.replace(dest_file)
    except Exception as exc:
        tmp_file.unlink(missing_ok=True)
        print(f"ERROR writing memory file: {exc}", file=sys.stderr)
        return 1

    if args.json:
        payload: Dict[str, Any] = {
            "id": doc_id,
            "path": str(dest_file),
            "kind": kind,
            "title": title,
            "trust": MANDATORY_TRUST,
        }
        if valid_until:
            payload["valid_until"] = valid_until
        if validated_refs:
            payload["source_refs"] = validated_refs
        print(json.dumps(payload))
    else:
        print(f"[MEMORY-VAULT] Saved memory: {doc_id}")
        print(f"  Kind:  {kind}")
        print(f"  Title: {title}")
        print(f"  Trust: {MANDATORY_TRUST} (unreviewed invariant)")
        if valid_until:
            print(f"  Valid: {valid_until}")
        if validated_refs:
            print(f"  Refs:  {len(validated_refs)} source_ref(s)")
        print(f"  File:  {dest_file}")

    return 0


def cmd_search(args: argparse.Namespace) -> int:
    """Bounded lexical search across memory documents."""
    query = (args.query or "").strip().lower()
    if not query:
        print("ERROR: Search query cannot be empty.", file=sys.stderr)
        return 1

    vault_root = resolve_vault_root(args.vault_root)
    scopes = [args.scope] if args.scope != "all" else list(VALID_SCOPES)
    limit = 20 if args.limit is None else args.limit
    if isinstance(limit, bool) or not isinstance(limit, int) or limit < 0:
        print("ERROR: --limit must be a non-negative integer.", file=sys.stderr)
        return 2

    results: List[Dict[str, Any]] = []

    for scope in scopes:
        scope_dir = resolve_scope_dir(vault_root, scope)
        if not scope_dir.is_dir():
            continue
        for md_file in scope_dir.glob("*/*.md"):
            if md_file.name.startswith("."):
                continue
            try:
                text = md_file.read_text(encoding="utf-8")
                fm, body = parse_frontmatter(text)
                title = str(fm.get("title", "")).lower()
                tags = [str(t).lower() for t in fm.get("tags", [])]
                body_lower = body.lower()

                if query in title or any(query in t for t in tags) or query in body_lower:
                    # Extract snippet
                    idx = body_lower.find(query)
                    start = max(0, idx - 40)
                    end = min(len(body), idx + len(query) + 40)
                    snippet = body[start:end].replace("\n", " ").strip()
                    results.append(
                        {
                            "id": fm.get("id", md_file.stem),
                            "kind": fm.get("kind", md_file.parent.name),
                            "title": fm.get("title", ""),
                            "scope": scope,
                            "trust": fm.get("trust", "unknown"),
                            "created_at": fm.get("created_at", ""),
                            "tags": fm.get("tags", []),
                            "snippet": f"...{snippet}..." if idx != -1 else "",
                            "path": str(md_file),
                        }
                    )
            except Exception:
                continue

    # Sort results newest first
    results.sort(key=lambda r: str(r.get("created_at", "")), reverse=True)
    results = results[:limit]

    if args.json:
        print(json.dumps(results, indent=2))
    else:
        print(f"[MEMORY-VAULT] Search results for '{query}' ({len(results)} matches, limit {limit}):")
        if not results:
            print("  (no matches found)")
        for r in results:
            print(f"  [{r['id']}] ({r['kind']}, trust={r['trust']}) {r['title']}")
            if r["snippet"]:
                print(f"    Snippet: {r['snippet']}")

    return 0


def cmd_read(args: argparse.Namespace) -> int:
    """Read a memory document by ID."""
    doc_id = (args.id or "").strip()
    if not doc_id:
        print("ERROR: Memory document ID is required.", file=sys.stderr)
        return 1
    if not re.fullmatch(r"[A-Za-z0-9_-]+", doc_id):
        print(
            f"ERROR: Invalid memory document ID '{doc_id}'. Only alphanumeric characters, '-', and '_' are allowed.",
            file=sys.stderr,
        )
        return 1

    vault_root = resolve_vault_root(args.vault_root)
    scopes = [args.scope] if args.scope != "all" else list(VALID_SCOPES)

    target_file: Optional[Path] = None
    for scope in scopes:
        scope_dir = resolve_scope_dir(vault_root, scope)
        if not scope_dir.is_dir():
            continue
        scope_resolved = scope_dir.resolve()
        # Exact filename match within scope subdirectories, verified against traversal
        for md_file in scope_dir.glob(f"*/{doc_id}.md"):
            if md_file.name.startswith("."):
                continue
            if md_file.resolve().is_relative_to(scope_resolved):
                target_file = md_file
                break
        if target_file:
            break

    if not target_file or not target_file.is_file():
        print(f"ERROR: Memory document '{doc_id}' not found.", file=sys.stderr)
        return 1

    text = target_file.read_text(encoding="utf-8")
    if args.json:
        fm, body = parse_frontmatter(text)
        print(json.dumps({"metadata": fm, "body": body, "path": str(target_file)}, indent=2))
    else:
        print(text)

    return 0


def _run_git(repo_root: Path, git_args: List[str]) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        ["git", "-C", str(repo_root), *git_args],
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        timeout=10,
        shell=False,
    )


def _scan_stored_document_secrets(text: str, fm: Dict[str, Any]) -> List[str]:
    """Scan stored markdown document for secrets while exempting only validated @hex commit SHAs in source_refs."""
    valid_hex_shas: Set[str] = set()
    raw_refs = fm.get("source_refs")
    if isinstance(raw_refs, list):
        for ref in raw_refs:
            if isinstance(ref, str):
                try:
                    parsed = parse_source_ref(ref)
                    if parsed["hex_sha"]:
                        valid_hex_shas.add(parsed["hex_sha"])
                except ValueError:
                    pass

    if not valid_hex_shas:
        return scan_for_secrets(text)

    lines = text.splitlines(keepends=True)
    if len(lines) < 3 or lines[0].strip() != "---":
        return scan_for_secrets(text)
    end_idx = -1
    for i in range(1, len(lines)):
        if lines[i].strip() == "---":
            end_idx = i
            break
    if end_idx == -1:
        return scan_for_secrets(text)

    sanitized_lines: List[str] = [lines[0]]
    in_source_refs = False
    for line in lines[1:end_idx]:
        stripped = line.strip()
        if stripped.startswith("source_refs:"):
            in_source_refs = stripped == "source_refs:"
            mod = line
            for sha in valid_hex_shas:
                mod = re.sub(rf"@{re.escape(sha)}\b", "@COMMIT_SHA_EXEMPT", mod, flags=re.IGNORECASE)
            sanitized_lines.append(mod)
            continue
        if in_source_refs and stripped.startswith("- "):
            mod = line
            for sha in valid_hex_shas:
                mod = re.sub(rf"@{re.escape(sha)}\b", "@COMMIT_SHA_EXEMPT", mod, flags=re.IGNORECASE)
            sanitized_lines.append(mod)
            continue
        if stripped and not stripped.startswith("#"):
            in_source_refs = False
        sanitized_lines.append(line)
    sanitized_lines.extend(lines[end_idx:])
    return scan_for_secrets("".join(sanitized_lines))


def cmd_doctor(args: argparse.Namespace) -> int:
    """Audit vault integrity, schema conformance, anti-poisoning invariants, and optional staleness."""
    vault_root = resolve_vault_root(args.vault_root)
    scopes = [args.scope] if args.scope != "all" else list(VALID_SCOPES)
    check_staleness = bool(getattr(args, "check_staleness", False))
    emit_json = bool(getattr(args, "json", False))
    repo_root = (
        Path(args.repo_root).resolve()
        if getattr(args, "repo_root", None)
        else Path.cwd().resolve()
    )

    errors: List[str] = []
    warnings: List[str] = []
    stale_findings: List[Dict[str, Any]] = []
    scanned_count = 0
    git_available = False
    as_of_dt = datetime.datetime.now(datetime.timezone.utc)

    def _emit_and_return(code: int) -> int:
        if emit_json:
            payload = {
                "ok": code == 0,
                "vault_root": str(vault_root),
                "scanned": scanned_count,
                "scopes": scopes,
                "check_staleness": check_staleness,
                "as_of": as_of_dt.isoformat(),
                "repo_root": str(repo_root) if check_staleness else None,
                "git_available": git_available if check_staleness else None,
                "warnings": warnings,
                "errors": errors,
                "stale_findings": stale_findings,
            }
            print(json.dumps(payload, indent=2))
            return code
        if not vault_root.is_dir():
            print("Doctor Audit FAILED:")
            for e in errors:
                print(f"  - {e}")
            return code
        print(f"[MEMORY-VAULT DOCTOR] Scanned {scanned_count} document(s) across {len(scopes)} scope(s).")
        if warnings:
            print(f"Warnings ({len(warnings)}):")
            for w in warnings:
                print(f"  [WARN] {w}")
        if errors:
            print(f"Errors ({len(errors)}):")
            for e in errors:
                print(f"  [ERROR] {e}")
            return code
        print("Status: HEALTHY. Anti-poisoning invariant verified (all memories passive & unreviewed).")
        return code

    as_of_raw = getattr(args, "as_of", None)
    if as_of_raw is not None:
        try:
            as_of_dt, _ = parse_iso_datetime(str(as_of_raw), end_of_day_if_date=False)
        except ValueError as exc:
            errors.append(f"Invalid --as-of timestamp '{as_of_raw}': {exc}")
            return _emit_and_return(1)

    if not vault_root.is_dir():
        errors.append(f"Vault root does not exist: {vault_root}")
        return _emit_and_return(1)

    if check_staleness:
        if shutil.which("git") and repo_root.is_dir():
            try:
                wt_res = _run_git(repo_root, ["rev-parse", "--is-inside-work-tree"])
                git_available = wt_res.returncode == 0 and wt_res.stdout.strip().lower() == "true"
            except Exception:
                git_available = False
        if not git_available:
            warnings.append(
                f"Git unavailable or repo_root is not a git work tree ({repo_root}); @commit checks skipped."
            )

    # Check root gitignore
    root_gitignore = vault_root / ".gitignore"
    if not root_gitignore.is_file() or FAIL_CLOSED_GITIGNORE.strip() not in root_gitignore.read_text(encoding="utf-8"):
        warnings.append(f"Root .gitignore missing or incomplete at {root_gitignore}")

    for scope in scopes:
        scope_dir = resolve_scope_dir(vault_root, scope)
        if not scope_dir.is_dir():
            continue

        scope_gitignore = scope_dir / ".gitignore"
        if not scope_gitignore.is_file() or FAIL_CLOSED_GITIGNORE.strip() not in scope_gitignore.read_text(encoding="utf-8"):
            warnings.append(f"Fail-closed .gitignore missing in scope: {scope_dir}")

        for md_file in sorted(scope_dir.glob("*/*.md")):
            if md_file.name.startswith("."):
                continue
            scanned_count += 1
            rel_path = md_file.relative_to(vault_root)
            try:
                text = md_file.read_text(encoding="utf-8")
            except Exception as exc:
                errors.append(f"{rel_path}: unreadable file: {exc}")
                continue

            fm, body = parse_frontmatter(text)
            if not fm:
                errors.append(f"{rel_path}: missing or invalid YAML frontmatter")
                continue

            # Invariant: schema check
            if fm.get("schema") != SCHEMA_VERSION:
                errors.append(f"{rel_path}: invalid schema '{fm.get('schema')}', expected '{SCHEMA_VERSION}'")

            # CRITICAL Anti-poisoning Invariant: trust MUST be "unreviewed"
            trust = fm.get("trust")
            if trust != MANDATORY_TRUST:
                errors.append(
                    f"{rel_path}: SECURITY INVARIANT VIOLATION: trust is '{trust}', "
                    f"must be strictly '{MANDATORY_TRUST}'"
                )

            # Kind check
            kind = fm.get("kind")
            if kind not in VALID_KINDS:
                errors.append(f"{rel_path}: unknown kind '{kind}'")

            # Status check
            status = fm.get("status")
            if status not in VALID_STATUSES:
                errors.append(f"{rel_path}: invalid status '{status}'")

            # Secret / credential check on existing file
            secrets = _scan_stored_document_secrets(text, fm)
            if secrets:
                errors.append(f"{rel_path}: secret/credential detected: {secrets[0]}")

            # Injection check on existing file
            injections = scan_for_injections(text)
            if injections:
                errors.append(f"{rel_path}: prompt injection signature detected: {injections[0]}")

            # Syntax check for optional valid_until and source_refs
            valid_dt: Optional[datetime.datetime] = None
            raw_vu = fm.get("valid_until")
            if raw_vu is not None and raw_vu != "":
                if not isinstance(raw_vu, str):
                    errors.append(f"{rel_path}: invalid valid_until (must be ISO 8601 string)")
                else:
                    try:
                        valid_dt, _ = parse_iso_datetime(raw_vu, end_of_day_if_date=True)
                    except ValueError as exc:
                        errors.append(f"{rel_path}: invalid valid_until '{raw_vu}': {exc}")

            parsed_refs: List[Dict[str, Any]] = []
            raw_refs = fm.get("source_refs")
            if raw_refs is not None:
                if not isinstance(raw_refs, list):
                    errors.append(f"{rel_path}: invalid source_refs (must be a list)")
                else:
                    for ref in raw_refs:
                        try:
                            parsed_refs.append(parse_source_ref(str(ref)))
                        except ValueError as exc:
                            errors.append(f"{rel_path}: invalid source_ref '{ref}': {exc}")

            if not check_staleness:
                continue
            if status in {"superseded", "deprecated"}:
                continue

            doc_id = str(fm.get("id", md_file.stem))
            if valid_dt is not None and valid_dt < as_of_dt:
                msg = f"{rel_path}: expired valid_until '{raw_vu}' (< {as_of_dt.isoformat()})"
                errors.append(msg)
                stale_findings.append(
                    {"id": doc_id, "file": str(rel_path), "reason": "expired_valid_until", "detail": msg}
                )

            for pref in parsed_refs:
                target_file = (repo_root / pref["path"]).resolve()
                if not target_file.is_relative_to(repo_root):
                    msg = f"{rel_path}: source_ref escapes repo_root: {pref['canonical']}"
                    errors.append(msg)
                    stale_findings.append(
                        {"id": doc_id, "file": str(rel_path), "reason": "path_escape", "detail": msg}
                    )
                    continue
                if not target_file.is_file():
                    msg = f"{rel_path}: missing source_ref file '{pref['path']}'"
                    errors.append(msg)
                    stale_findings.append(
                        {"id": doc_id, "file": str(rel_path), "reason": "missing_file", "detail": msg}
                    )
                    continue

                if pref["start_line"] is not None:
                    try:
                        file_lines = target_file.read_text(encoding="utf-8", errors="replace").splitlines()
                    except Exception as exc:
                        msg = f"{rel_path}: unreadable source_ref '{pref['path']}': {exc}"
                        errors.append(msg)
                        stale_findings.append(
                            {"id": doc_id, "file": str(rel_path), "reason": "unreadable_file", "detail": msg}
                        )
                        continue
                    total_lines = len(file_lines)
                    end_line = pref["end_line"] if pref["end_line"] is not None else pref["start_line"]
                    if pref["start_line"] > total_lines or end_line > total_lines:
                        msg = (
                            f"{rel_path}: source_ref line range out of bounds "
                            f"({pref['canonical']}, file has {total_lines} lines)"
                        )
                        errors.append(msg)
                        stale_findings.append(
                            {"id": doc_id, "file": str(rel_path), "reason": "line_out_of_bounds", "detail": msg}
                        )

                commit = pref["commit"]
                if commit and git_available:
                    try:
                        c_check = _run_git(repo_root, ["rev-parse", "--verify", "--quiet", f"{commit}^{{commit}}"])
                        if c_check.returncode != 0:
                            msg = f"{rel_path}: source_ref commit '{commit}' not found in git history"
                            errors.append(msg)
                            stale_findings.append(
                                {"id": doc_id, "file": str(rel_path), "reason": "missing_commit", "detail": msg}
                            )
                            continue
                        f_check = _run_git(repo_root, ["cat-file", "-e", f"{commit}:{pref['path']}"])
                        if f_check.returncode != 0:
                            msg = f"{rel_path}: '{pref['path']}' did not exist at commit '{commit}'"
                            errors.append(msg)
                            stale_findings.append(
                                {"id": doc_id, "file": str(rel_path), "reason": "missing_at_commit", "detail": msg}
                            )
                            continue
                        d_check = _run_git(repo_root, ["diff", "--name-only", commit, "--", pref["path"]])
                        if d_check.returncode == 0 and d_check.stdout.strip():
                            msg = f"{rel_path}: '{pref['path']}' modified since commit '{commit}'"
                            errors.append(msg)
                            stale_findings.append(
                                {"id": doc_id, "file": str(rel_path), "reason": "modified_since_commit", "detail": msg}
                            )
                    except Exception as exc:
                        warnings.append(f"{rel_path}: git check skipped for '{pref['canonical']}': {exc}")

    return _emit_and_return(1 if errors else 0)


def run_self_test() -> int:
    """Run hermetic verification of frontmatter, lineage validation, secrets, and staleness."""
    with tempfile.TemporaryDirectory() as tmp:
        tmp_path = Path(tmp)
        repo = tmp_path / "repo"
        repo.mkdir()
        vault = tmp_path / "vault"

        target = repo / "app.py"
        target.write_text("line1\nline2\nline3\nline4\nline5\n", encoding="utf-8")
        unrelated = repo / "other.py"
        unrelated.write_text("other = 1\n", encoding="utf-8")

        # Test frontmatter parsing with flow lists, null, and #L1-L50
        sample_md = (
            "---\n"
            'schema: "agent.memory.v1"\n'
            'id: "mem-1"\n'
            'kind: "fact"\n'
            'title: "Test"\n'
            'scope: "project"\n'
            'trust: "unreviewed"\n'
            'status: "active"\n'
            'created_at: "2026-12-03T00:00:00+00:00"\n'
            "valid_until: null\n"
            'tags: ["a", "b"]\n'
            'source_refs: ["app.py#L1-L5@HEAD"]\n'
            "---\n\nBody.\n"
        )
        fm, body = parse_frontmatter(sample_md)
        assert fm["valid_until"] is None
        assert fm["tags"] == ["a", "b"]
        assert fm["source_refs"] == ["app.py#L1-L5@HEAD"]
        assert body.strip() == "Body."

        # Negative parse_source_ref & parse_iso_datetime checks
        for bad_ref in ("../etc/passwd#L1", "/abs/path#L1", "C:\\win\\a.py#L1", "a.py#L0", "a.py#L5-L2", "a.py@-flag", "a.py#L1@a..b", "bare-no-ref"):
            try:
                parse_source_ref(bad_ref)
                raise AssertionError(f"Expected ValueError for {bad_ref}")
            except ValueError:
                pass
        for bad_dt in ("2026-02-30", "not-a-date"):
            try:
                parse_iso_datetime(bad_dt)
                raise AssertionError(f"Expected ValueError for {bad_dt}")
            except ValueError:
                pass

        # Initialize vault and test git staleness if git is installed
        assert cmd_init(argparse.Namespace(vault_root=str(vault), scope="project")) == 0
        sha = "0123456789abcdef0123456789abcdef01234567"
        if shutil.which("git"):
            subprocess.run(["git", "-C", str(repo), "init"], check=True, capture_output=True, text=True)
            subprocess.run(["git", "-C", str(repo), "config", "user.email", "test@example.com"], check=True, capture_output=True, text=True)
            subprocess.run(["git", "-C", str(repo), "config", "user.name", "Tester"], check=True, capture_output=True, text=True)
            subprocess.run(["git", "-C", str(repo), "add", "."], check=True, capture_output=True, text=True)
            subprocess.run(["git", "-C", str(repo), "commit", "-m", "init"], check=True, capture_output=True, text=True)
            sha = _run_git(repo, ["rev-parse", "HEAD"]).stdout.strip()

        # Save with 40-char hex SHA in source_refs + valid_until -> must pass
        save_ns = argparse.Namespace(
            vault_root=str(vault),
            title="Lineage Fact",
            kind="fact",
            tags="lineage",
            body="Verified reference note.",
            scope="project",
            stdin=False,
            json=False,
            source_refs=[f"app.py#L1-L3@{sha}"],
            valid_until="2026-12-31",
        )
        assert cmd_save(save_ns) == 0

        # Same hex SHA in body (including unquoted key=<hex>) must STILL be blocked by secret scanner
        for leaked_body in (f"Leaked {sha}", f"secret={sha}", f"api_key={sha}"):
            bad_save = argparse.Namespace(**{**vars(save_ns), "body": leaked_body, "source_refs": []})
            assert cmd_save(bad_save) == 1
        bad_ref_secret = argparse.Namespace(**{**vars(save_ns), "source_refs": [f"secret={sha}#L1"]})
        assert cmd_save(bad_ref_secret) == 1

        # Clean doctor --check-staleness on 2026-12-31
        doc_ns = argparse.Namespace(
            vault_root=str(vault),
            scope="all",
            check_staleness=True,
            repo_root=str(repo),
            as_of="2026-12-31",
            json=False,
        )
        assert cmd_doctor(doc_ns) == 0

        # Expired valid_until on 2027-01-01 -> exit 1
        assert cmd_doctor(argparse.Namespace(**{**vars(doc_ns), "as_of": "2027-01-01"})) == 1

        # Modifying unrelated file keeps doctor clean; modifying tracked app.py triggers staleness
        if shutil.which("git"):
            unrelated.write_text("other = 2\n", encoding="utf-8")
            subprocess.run(["git", "-C", str(repo), "add", "other.py"], check=True, capture_output=True, text=True)
            subprocess.run(["git", "-C", str(repo), "commit", "-m", "touch other"], check=True, capture_output=True, text=True)
            assert cmd_doctor(doc_ns) == 0

            target.write_text("line1\nline2\nchanged\nline4\nline5\n", encoding="utf-8")
            assert cmd_doctor(doc_ns) == 1
            target.write_text("line1\nline2\nline3\nline4\nline5\n", encoding="utf-8")

        # Out-of-bounds ref check
        oob_save = argparse.Namespace(**{**vars(save_ns), "title": "OOB", "source_refs": ["app.py#L1-L99"], "valid_until": None})
        assert cmd_save(oob_save) == 0
        assert cmd_doctor(doc_ns) == 1

    print("manage-memory-vault.py --self-test PASSED.")
    return 0


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Unreviewed Memory Vault Manager: passive context storage with anti-poisoning architecture."
    )
    parser.add_argument(
        "--vault-root",
        type=str,
        default=None,
        help="Vault root directory (default: .agent/memory).",
    )
    parser.add_argument(
        "--self-test",
        action="store_true",
        help="Run built-in hermetic verification suite.",
    )
    subparsers = parser.add_subparsers(dest="command", required=False)

    # init
    p_init = subparsers.add_parser("init", help="Initialize memory vault directory structure.")
    p_init.add_argument(
        "--scope",
        choices=["project", "team", "user", "all"],
        default="project",
        help="Scope to initialize (default: project).",
    )

    # save
    p_save = subparsers.add_parser("save", help="Atomically save a memory document with unreviewed trust.")
    p_save.add_argument("--title", required=True, help="Memory document title.")
    p_save.add_argument(
        "--kind",
        choices=sorted(VALID_KINDS),
        required=True,
        help="Memory kind classification.",
    )
    p_save.add_argument("--tags", default="", help="Comma-separated tags.")
    p_save.add_argument("--body", default=None, help="Document markdown body.")
    p_save.add_argument(
        "--scope",
        choices=["project", "team", "user"],
        default="project",
        help="Scope (default: project).",
    )
    p_save.add_argument(
        "--source-refs",
        action="append",
        default=[],
        help="Source lineage reference(s) path#lines@commit (repeatable or comma-separated).",
    )
    p_save.add_argument(
        "--valid-until",
        default=None,
        help="Optional ISO 8601 expiration date/datetime (e.g., 2026-12-31).",
    )
    p_save.add_argument("--stdin", action="store_true", help="Read body from stdin.")
    p_save.add_argument("--json", action="store_true", help="Output result as JSON.")

    # search
    p_search = subparsers.add_parser("search", help="Search memory documents by keyword.")
    p_search.add_argument("query", help="Lexical search query string.")
    p_search.add_argument(
        "--scope",
        choices=["project", "team", "user", "all"],
        default="all",
        help="Scope to search in (default: all).",
    )
    p_search.add_argument("--limit", type=int, default=20, help="Max results (default: 20).")
    p_search.add_argument("--json", action="store_true", help="Output results as JSON.")

    # read
    p_read = subparsers.add_parser("read", help="Read a memory document by ID.")
    p_read.add_argument("id", help="Memory document ID.")
    p_read.add_argument(
        "--scope",
        choices=["project", "team", "user", "all"],
        default="all",
        help="Scope to search in (default: all).",
    )
    p_read.add_argument("--json", action="store_true", help="Output as JSON.")

    # doctor
    p_doctor = subparsers.add_parser("doctor", help="Audit memory vault integrity and anti-poisoning invariants.")
    p_doctor.add_argument(
        "--scope",
        choices=["project", "team", "user", "all"],
        default="all",
        help="Scope to audit (default: all).",
    )
    p_doctor.add_argument(
        "--check-staleness",
        action="store_true",
        help="Check valid_until expiration and source_refs file/line/git staleness.",
    )
    p_doctor.add_argument(
        "--repo-root",
        default=None,
        help="Repository root for source_refs verification (default: cwd).",
    )
    p_doctor.add_argument(
        "--as-of",
        default=None,
        help="Override current UTC date/datetime (ISO 8601) for expiration checks.",
    )
    p_doctor.add_argument("--json", action="store_true", help="Output audit result as JSON.")

    args = parser.parse_args()

    if args.self_test:
        return run_self_test()

    if not args.command:
        parser.error("the following arguments are required: command (or --self-test)")

    cmd_map = {
        "init": cmd_init,
        "save": cmd_save,
        "search": cmd_search,
        "read": cmd_read,
        "doctor": cmd_doctor,
    }

    return cmd_map[args.command](args)


if __name__ == "__main__":
    sys.exit(main())
