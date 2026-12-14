"""Shared constants and session-cached read-only helpers for the test suite."""

from __future__ import annotations

import copy
import importlib.util
import json
import subprocess
import sys
from pathlib import Path
from typing import Any

REPO_ROOT = Path(__file__).resolve().parent.parent
PACK_VERSION = (REPO_ROOT / "VERSION").read_text(encoding="utf-8").strip()

_JSON_CACHE: dict[str, Any] = {}
_SCRIPT_CACHE: dict[tuple[str, ...], subprocess.CompletedProcess[str]] = {}


def load_repo_json(rel_path: str) -> Any:
    """Load and cache a repository JSON file, returning a deep copy to isolate callers."""
    if rel_path not in _JSON_CACHE:
        target = REPO_ROOT / rel_path
        _JSON_CACHE[rel_path] = json.loads(target.read_text(encoding="utf-8"))
    return copy.deepcopy(_JSON_CACHE[rel_path])


def run_script_clean(rel_script: str, *args: str) -> subprocess.CompletedProcess[str]:
    """Run a repository Python script once per (rel_script, args) on an unmodified repo.

    Only for read-only assertions about a clean baseline. Tests that mutate repo
    files, pass temp paths, or stress concurrency must invoke subprocess directly.
    """
    key = (rel_script, *args)
    if key not in _SCRIPT_CACHE:
        _SCRIPT_CACHE[key] = subprocess.run(
            [sys.executable, str(REPO_ROOT / rel_script), *args],
            capture_output=True,
            text=True,
            cwd=str(REPO_ROOT),
            timeout=120,
            check=False,
        )
    return _SCRIPT_CACHE[key]


def validate_all_clean(*args: str) -> subprocess.CompletedProcess[str]:
    """Cached wrapper for clean baseline `core/scripts/validate-all.py` runs."""
    return run_script_clean("core/scripts/validate-all.py", *args)


def sync_plugin_self_test_clean() -> subprocess.CompletedProcess[str]:
    """Cached wrapper for clean `core/scripts/sync-antigravity-plugin.py --self-test`."""
    return run_script_clean("core/scripts/sync-antigravity-plugin.py", "--self-test")


def load_module(name: str, path: Path):
    """Load a standalone Python script or module from an explicit file path."""
    spec = importlib.util.spec_from_file_location(name, path)
    assert spec is not None and spec.loader is not None, f"Cannot load {path}"
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod
