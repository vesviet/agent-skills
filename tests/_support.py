"""Shared constants and session-cached read-only helpers for the test suite."""

from __future__ import annotations

import copy
import json
import subprocess
import sys
from pathlib import Path
from typing import Any

REPO_ROOT = Path(__file__).resolve().parent.parent
PACK_VERSION = (REPO_ROOT / "VERSION").read_text(encoding="utf-8").strip()

_JSON_CACHE: dict[str, Any] = {}
_VALIDATE_ALL_CACHE: dict[tuple[str, ...], subprocess.CompletedProcess[str]] = {}
_SYNC_PLUGIN_SELF_TEST_CACHE: subprocess.CompletedProcess[str] | None = None


def load_repo_json(rel_path: str) -> Any:
    """Load and cache a repository JSON file, returning a deep copy to isolate callers."""
    if rel_path not in _JSON_CACHE:
        target = REPO_ROOT / rel_path
        _JSON_CACHE[rel_path] = json.loads(target.read_text(encoding="utf-8"))
    return copy.deepcopy(_JSON_CACHE[rel_path])


def validate_all_clean(*args: str) -> subprocess.CompletedProcess[str]:
    """Run validate-all.py once per distinct argv on the unmodified repo and reuse the result.

    Only for read-only assertions about a clean baseline. Tests that tamper with
    repository files or stress concurrency must invoke the script directly.
    """
    if args not in _VALIDATE_ALL_CACHE:
        _VALIDATE_ALL_CACHE[args] = subprocess.run(
            [sys.executable, str(REPO_ROOT / "core" / "scripts" / "validate-all.py"), *args],
            capture_output=True,
            text=True,
            cwd=str(REPO_ROOT),
            timeout=120,
            check=False,
        )
    return _VALIDATE_ALL_CACHE[args]


def sync_plugin_self_test_clean() -> subprocess.CompletedProcess[str]:
    """Run sync-antigravity-plugin.py --self-test once per session on unmodified repo."""
    global _SYNC_PLUGIN_SELF_TEST_CACHE
    if _SYNC_PLUGIN_SELF_TEST_CACHE is None:
        _SYNC_PLUGIN_SELF_TEST_CACHE = subprocess.run(
            [
                sys.executable,
                str(REPO_ROOT / "core" / "scripts" / "sync-antigravity-plugin.py"),
                "--self-test",
            ],
            capture_output=True,
            text=True,
            cwd=str(REPO_ROOT),
            timeout=120,
            check=False,
        )
    return _SYNC_PLUGIN_SELF_TEST_CACHE
