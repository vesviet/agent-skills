# Test Suite Layout

The Python test suite under `tests/` is organized by domain:

| Directory | Scope | Marker |
|---|---|---|
| `tests/ci/` | Core validators, JSON schemas, A2A protocol, docs, evals, skill regression | `-m ci` |
| `tests/harness/` | Runtime gates, adapters, audit replay, profile scoping, E2E harness suite | `-m harness` |
| `tests/memory/` | Memory hygiene, pruning, compaction, and vault lineage | `-m memory` |
| `tests/packs/` | Domain packs (`lease`, `maylanh`, `mmo`, `retail`, `shoppe`, `stocktake`, `legal`, `vesviet`) | `-m packs` |
| `tests/policy/` | Policy-as-code, lethal scanner, sandbox exec, ECC hooks, prompt injection | `-m policy` |
| `tests/roles/` | Role challenge suites and empirical checklists | `-m roles` |
| `tests/npm/` | Node CLI and npm packaging tests (`node --test tests/npm/*.mjs`) | — |
| `tests/{evals,fixtures,pressure-scenarios}/` | Static evaluation corpora, fixtures, and pressure scenarios | — |

## Shared Helpers & Markers

- [`_support.py`](_support.py): `REPO_ROOT`, `PACK_VERSION`, `load_repo_json()`, `load_module()`, `validate_all_clean()`, `sync_plugin_self_test_clean()`.
- [`conftest.py`](conftest.py): session fixtures (`repo_root`, `pack_version`, `repo_json_loader`, `validate_all_session`) and automatic `slow`, `subprocess`, `env_dependent`, plus domain markers.
- `_harness_e2e_helpers.py`, `_runtime_gate_helpers.py`: shared fixtures/helpers for split E2E and runtime gate suites.

## Common Commands

```bash
# Always run pytest sequentially (tests mutate temporary repo paths in-place)
python -m pytest tests/ -q

# Fast dev loop (~4m vs ~5.3m), excluding >= 3s slow tests
python -m pytest tests/ -q -m "not slow"

# Run a single domain
python -m pytest -m policy -q

# Standalone unittest still works directly
python -m unittest tests/harness/test_finish_gate.py
```
