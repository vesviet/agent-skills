#!/usr/bin/env python3
"""Multi-harness rig control plane with SQLite-backed worker state and budget locks."""

from __future__ import annotations

import argparse
import datetime as dt
import json
import math
import sqlite3
import sys
import uuid
from contextlib import contextmanager
from pathlib import Path, PurePosixPath
from typing import Any, Iterator

try:
    import yaml
except ImportError:
    yaml = None  # type: ignore

ROOT = Path(__file__).resolve().parents[2]
SUPPORTED_HARNESSES = {"claude", "codex", "cursor", "antigravity", "gemini", "generic"}
VALID_VERDICTS = ("approved", "rejected", "halted")


@contextmanager
def _connect(db_path: Path) -> Iterator[sqlite3.Connection]:
    conn = sqlite3.connect(str(db_path))
    conn.execute("PRAGMA foreign_keys = ON")
    try:
        yield conn
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()


def _strip_yaml_comment(raw: str) -> str:
    """Strip inline `#` comments outside single/double quotes."""
    in_quote: str | None = None
    escaped = False
    for idx, ch in enumerate(raw):
        if escaped:
            escaped = False
            continue
        if in_quote == '"' and ch == "\\":
            escaped = True
            continue
        if ch in ('"', "'"):
            if in_quote is None:
                in_quote = ch
            elif in_quote == ch:
                in_quote = None
        elif ch == "#" and in_quote is None:
            return raw[:idx].rstrip()
    return raw.rstrip()


def _unquote(val: str) -> Any:
    s = val.strip()
    if len(s) >= 2 and ((s[0] == '"' and s[-1] == '"') or (s[0] == "'" and s[-1] == "'")):
        return s[1:-1]
    try:
        return int(s) if "." not in s else float(s)
    except ValueError:
        return s


def _parse_yaml_fallback(text: str) -> dict[str, Any]:
    """Minimal stdlib YAML parser supporting rig top-level dicts and worker item lists."""
    result: dict[str, Any] = {}
    section: str | None = None
    current_worker: dict[str, Any] | None = None
    for raw in text.splitlines():
        clean = _strip_yaml_comment(raw)
        if not clean.strip():
            continue
        indent = len(clean) - len(clean.lstrip())
        stripped = clean.strip()
        if indent == 0 and ":" in stripped:
            k, v = stripped.split(":", 1)
            k = k.strip()
            v = v.strip()
            if v:
                result[k] = _unquote(v)
                section = None
            else:
                result[k] = [] if k == "workers" else {}
                section = k
            current_worker = None
        elif section == "budget" and ":" in stripped:
            k, v = stripped.split(":", 1)
            result["budget"][k.strip()] = _unquote(v)
        elif section == "workers":
            if stripped.startswith("- "):
                current_worker = {}
                result["workers"].append(current_worker)
                rest = stripped[2:].strip()
                if ":" in rest:
                    k, v = rest.split(":", 1)
                    current_worker[k.strip()] = _unquote(v)
            elif current_worker is not None and ":" in stripped:
                k, v = stripped.split(":", 1)
                current_worker[k.strip()] = _unquote(v)
    return result


def _parse_rig_file(path: Path) -> dict[str, Any]:
    text = path.read_text(encoding="utf-8")
    if path.suffix.lower() == ".json":
        return json.loads(text)
    if yaml is not None:
        return yaml.safe_load(text) or {}
    return _parse_yaml_fallback(text)


def _valid_scope(scope: str) -> bool:
    s = (scope or ".").strip().replace("\\", "/")
    if not s or s.startswith("/") or (len(s) >= 2 and s[1] == ":"):
        return False
    return ".." not in PurePosixPath(s).parts


def validate_rig_config(config: dict[str, Any], roles_dir: Path | None = None) -> list[str]:
    """Validate rig YAML structure, finite budgets, safe scopes, valid roles, and harnesses."""
    errors: list[str] = []
    if not isinstance(config, dict):
        return ["Rig configuration must be a YAML/JSON object"]
    if not config.get("rig_name"):
        errors.append("Missing required top-level field: rig_name")

    budget = config.get("budget") or {}
    raw_max_usd = budget.get("max_total_usd")
    max_usd: float | None = None
    try:
        if raw_max_usd is not None and not isinstance(raw_max_usd, bool):
            max_usd = float(raw_max_usd)
    except (TypeError, ValueError):
        max_usd = None
    if max_usd is None or not math.isfinite(max_usd) or max_usd <= 0:
        errors.append("budget.max_total_usd must be a finite positive number")

    workers = config.get("workers") or []
    if not workers:
        errors.append("At least one worker must be declared under workers")

    active_roles_dir = roles_dir if roles_dir is not None else (ROOT / "core" / "roles")
    seen_ids: set[str] = set()
    worker_budget_sum = 0.0
    for idx, w in enumerate(workers):
        wid = w.get("id")
        if not wid:
            errors.append(f"workers[{idx}] missing id")
        elif wid in seen_ids:
            errors.append(f"Duplicate worker id: {wid}")
        else:
            seen_ids.add(wid)

        harness = w.get("harness")
        if harness not in SUPPORTED_HARNESSES:
            errors.append(f"workers[{idx}] unsupported harness {harness!r}")

        role = str(w.get("role") or "").strip()
        if not role:
            errors.append(f"workers[{idx}] missing role")
        elif active_roles_dir.is_dir() and not (active_roles_dir / f"{role}.md").is_file():
            errors.append(f"workers[{idx}] unknown role {role!r}")

        scope = str(w.get("scope") or ".")
        if not _valid_scope(scope):
            errors.append(f"workers[{idx}] unsafe scope path {scope!r}")

        raw_w_usd = w.get("max_usd")
        try:
            w_usd = -1.0 if isinstance(raw_w_usd, bool) else float(raw_w_usd or 0.0)
        except (TypeError, ValueError):
            w_usd = -1.0
        if not math.isfinite(w_usd) or w_usd <= 0:
            errors.append(f"workers[{idx}] max_usd must be a finite positive number")
        else:
            worker_budget_sum += w_usd

    if max_usd is not None and math.isfinite(max_usd) and worker_budget_sum > max_usd:
        errors.append(
            f"Sum of worker max_usd ({worker_budget_sum:.2f}) exceeds budget.max_total_usd ({max_usd:.2f})"
        )
    return errors


def init_db(db_path: Path) -> None:
    """Create SQLite tables for rig runs, worker slices, and coordinator decisions."""
    db_path.parent.mkdir(parents=True, exist_ok=True)
    with _connect(db_path) as conn:
        conn.executescript(
            """
            CREATE TABLE IF NOT EXISTS rig_runs (
                run_id TEXT PRIMARY KEY,
                rig_name TEXT NOT NULL,
                status TEXT NOT NULL,
                max_total_usd REAL NOT NULL,
                created_at TEXT NOT NULL
            );
            CREATE TABLE IF NOT EXISTS rig_workers (
                run_id TEXT NOT NULL REFERENCES rig_runs(run_id),
                worker_id TEXT NOT NULL,
                harness TEXT NOT NULL,
                role TEXT NOT NULL,
                slice_scope TEXT NOT NULL,
                max_usd REAL NOT NULL,
                status TEXT NOT NULL,
                PRIMARY KEY (run_id, worker_id)
            );
            CREATE TABLE IF NOT EXISTS rig_decisions (
                decision_id TEXT PRIMARY KEY,
                run_id TEXT NOT NULL REFERENCES rig_runs(run_id),
                verdict TEXT NOT NULL,
                rationale TEXT NOT NULL,
                recorded_at TEXT NOT NULL
            );
            """
        )


def plan_run(config: dict[str, Any], db_path: Path, run_id: str | None = None) -> dict[str, Any]:
    """Validate rig config, initialize SQLite state, and register a planned execution run."""
    errors = validate_rig_config(config)
    if errors:
        raise ValueError("; ".join(errors))

    init_db(db_path)
    rid = run_id or f"rig-{uuid.uuid4().hex[:10]}"
    now = dt.datetime.now(dt.timezone.utc).isoformat().replace("+00:00", "Z")
    max_total = float(config["budget"]["max_total_usd"])

    try:
        with _connect(db_path) as conn:
            conn.execute(
                "INSERT INTO rig_runs (run_id, rig_name, status, max_total_usd, created_at) VALUES (?, ?, ?, ?, ?)",
                (rid, str(config["rig_name"]), "planned", max_total, now),
            )
            for w in config["workers"]:
                conn.execute(
                    "INSERT INTO rig_workers (run_id, worker_id, harness, role, slice_scope, max_usd, status) "
                    "VALUES (?, ?, ?, ?, ?, ?, ?)",
                    (
                        rid,
                        str(w["id"]),
                        str(w["harness"]),
                        str(w["role"]),
                        str(w.get("scope") or "."),
                        float(w["max_usd"]),
                        "queued",
                    ),
                )
    except sqlite3.IntegrityError as exc:
        raise ValueError(f"Duplicate run_id: {rid}") from exc
    return get_status(db_path, run_id=rid)


def record_decision(db_path: Path, run_id: str, verdict: str, rationale: str) -> dict[str, Any]:
    """Record coordinator go/no-go decision in SQLite state ledger for an existing run."""
    norm_verdict = (verdict or "").strip().lower()
    if norm_verdict not in VALID_VERDICTS:
        raise ValueError(f"Invalid verdict {verdict!r}; expected one of {VALID_VERDICTS}")
    init_db(db_path)
    did = f"dec-{uuid.uuid4().hex[:10]}"
    now = dt.datetime.now(dt.timezone.utc).isoformat().replace("+00:00", "Z")
    with _connect(db_path) as conn:
        exists = conn.execute("SELECT 1 FROM rig_runs WHERE run_id = ?", (run_id,)).fetchone()
        if exists is None:
            raise ValueError(f"Unknown run_id: {run_id}")
        conn.execute(
            "INSERT INTO rig_decisions (decision_id, run_id, verdict, rationale, recorded_at) VALUES (?, ?, ?, ?, ?)",
            (did, run_id, norm_verdict, rationale, now),
        )
        new_status = "approved" if norm_verdict == "approved" else "halted"
        conn.execute("UPDATE rig_runs SET status = ? WHERE run_id = ?", (new_status, run_id))
    return get_status(db_path, run_id=run_id)


def get_status(db_path: Path, run_id: str | None = None) -> dict[str, Any]:
    """Fetch current rig state, workers, and decisions from SQLite."""
    if not db_path.is_file():
        return {"runs": [], "workers": [], "decisions": []}
    with _connect(db_path) as conn:
        conn.row_factory = sqlite3.Row
        if run_id:
            runs = [dict(r) for r in conn.execute("SELECT * FROM rig_runs WHERE run_id = ?", (run_id,)).fetchall()]
            workers = [dict(r) for r in conn.execute("SELECT * FROM rig_workers WHERE run_id = ?", (run_id,)).fetchall()]
            decisions = [
                dict(r) for r in conn.execute("SELECT * FROM rig_decisions WHERE run_id = ?", (run_id,)).fetchall()
            ]
        else:
            runs = [dict(r) for r in conn.execute("SELECT * FROM rig_runs ORDER BY created_at DESC").fetchall()]
            workers = [dict(r) for r in conn.execute("SELECT * FROM rig_workers").fetchall()]
            decisions = [dict(r) for r in conn.execute("SELECT * FROM rig_decisions").fetchall()]
    return {"runs": runs, "workers": workers, "decisions": decisions}


def run_self_test() -> int:
    """Run offline self-test verifying rig validation, SQLite planning, and decision recording."""
    import tempfile

    example_rig = ROOT / "core" / "policies" / "rig.example.yaml"
    cfg = _parse_rig_file(example_rig)
    errors = validate_rig_config(cfg)
    assert not errors, f"Example rig failed validation: {errors}"

    with tempfile.TemporaryDirectory() as tmp:
        db = Path(tmp) / "rig-state.db"
        planned = plan_run(cfg, db, run_id="rig-selftest")
        assert planned["runs"][0]["status"] == "planned"
        assert len(planned["workers"]) == len(cfg["workers"])
        updated = record_decision(db, "rig-selftest", "approved", "All cross-harness checks green")
        assert updated["runs"][0]["status"] == "approved"
        assert len(updated["decisions"]) == 1
        try:
            record_decision(db, "nonexistent-run", "approved", "should fail")
            raise AssertionError("Expected ValueError for unknown run_id")
        except ValueError:
            pass

    print("PASS: rig-runner.py self-test")
    return 0


def main() -> int:
    parser = argparse.ArgumentParser(description="Multi-harness rig state ledger & budget control plane.")
    parser.add_argument("action", nargs="?", choices=["validate", "init", "plan", "record-decision", "status"], default="status")
    parser.add_argument("--rig", default=str(ROOT / "core" / "policies" / "rig.example.yaml"), help="Rig YAML/JSON file.")
    parser.add_argument("--db", default=str(ROOT / ".agent" / "rig-state.db"), help="SQLite state DB path.")
    parser.add_argument("--run-id", help="Rig run identifier.")
    parser.add_argument("--verdict", choices=VALID_VERDICTS, default="approved", help="Decision verdict for record-decision.")
    parser.add_argument("--rationale", default="", help="Decision rationale for record-decision.")
    parser.add_argument("--self-test", action="store_true", help="Run built-in self-test and exit.")
    args = parser.parse_args()

    if args.self_test:
        return run_self_test()

    db_path = Path(args.db)
    if args.action == "init":
        init_db(db_path)
        print(json.dumps({"initialized": str(db_path)}, indent=2))
        return 0
    if args.action == "validate":
        cfg = _parse_rig_file(Path(args.rig))
        errors = validate_rig_config(cfg)
        print(json.dumps({"valid": not errors, "errors": errors}, indent=2))
        return 0 if not errors else 1
    if args.action == "plan":
        cfg = _parse_rig_file(Path(args.rig))
        try:
            res = plan_run(cfg, db_path, run_id=args.run_id)
        except ValueError as exc:
            print(json.dumps({"ok": False, "error": str(exc)}, indent=2))
            return 1
        print(json.dumps(res, indent=2))
        return 0
    if args.action == "record-decision":
        if not args.run_id:
            print("ERROR: --run-id is required", file=sys.stderr)
            return 2
        try:
            res = record_decision(db_path, args.run_id, args.verdict, args.rationale)
        except ValueError as exc:
            print(json.dumps({"ok": False, "error": str(exc)}, indent=2))
            return 1
        print(json.dumps(res, indent=2))
        return 0

    print(json.dumps(get_status(db_path, run_id=args.run_id), indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
