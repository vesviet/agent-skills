"""Suite-wide pytest fixtures and marker assignment driven by measured behaviour."""

from __future__ import annotations

import sys
from pathlib import Path

import pytest

_TESTS_DIR = Path(__file__).resolve().parent
if str(_TESTS_DIR) not in sys.path:
    sys.path.insert(0, str(_TESTS_DIR))

from _support import PACK_VERSION, REPO_ROOT, load_repo_json, validate_all_clean

SLOW_TESTS = frozenset(
    {
        "test_t1_f12_npm_cli_test_suite_passes",
        "test_08_antigravity_skills_alignment_and_budget_compliance",
        "test_06_sync_antigravity_plugin_self_test",
        "test_t2_f13_readme_measured_proof_metrics_match_live_validators",
        "test_sarif_210_structural_invariants",
        "test_fail_fast_on_early_validator_stops_subsequent_execution",
        "test_fail_fast_on_discovery_manifest_failure",
        "test_04_pressure_evals_validate_and_replay",
        "test_31_finish_gate_blocks_subsecond_24h_untimestamped_masking_and_post_pass_deletion",
        "test_repeated_parallel_runs_stability",
        "test_26_check_policy_config_protection_covers_all_mutating_tools",
        "test_concurrent_multi_process_stress",
        "test_t2_f11_npm_pack_dry_run_includes_harness_presets_and_excludes_tests",
        "test_08_check_policy_self_test_and_passthrough",
    }
)
ENV_DEPENDENT_TESTS = frozenset(
    {
        "test_24_finish_gate_and_check_policy_extended_win32_repo_root",
        "test_save_sanitizes_newlines_and_escapes_yaml_frontmatter",
    }
)
DOMAIN_DIRS = frozenset({"ci", "harness", "memory", "packs", "policy", "roles"})

_subprocess_cache: dict[str, bool] = {}


@pytest.fixture(scope="session")
def repo_root() -> Path:
    return REPO_ROOT


@pytest.fixture(scope="session")
def pack_version() -> str:
    return PACK_VERSION


@pytest.fixture(scope="session")
def repo_json_loader():
    return load_repo_json


@pytest.fixture(scope="session")
def validate_all_session():
    return validate_all_clean


def _spawns_subprocess(path: Path) -> bool:
    key = str(path)
    if key not in _subprocess_cache:
        try:
            text = path.read_text(encoding="utf-8")
            _subprocess_cache[key] = (
                "subprocess" in text
                or "_harness_e2e_helpers" in text
                or "_runtime_gate_helpers" in text
                or "validate_all_clean" in text
                or "run_script_clean" in text
            )
        except OSError:
            _subprocess_cache[key] = False
    return _subprocess_cache[key]


def pytest_collection_modifyitems(config, items):
    for item in items:
        if item.name.split("[")[0] in SLOW_TESTS:
            item.add_marker(pytest.mark.slow)
        module = Path(str(item.fspath))
        if module.parent.name in DOMAIN_DIRS:
            item.add_marker(getattr(pytest.mark, module.parent.name))
        if item.name.split("[")[0] in ENV_DEPENDENT_TESTS:
            item.add_marker(pytest.mark.env_dependent)
        if _spawns_subprocess(module):
            item.add_marker(pytest.mark.subprocess)
