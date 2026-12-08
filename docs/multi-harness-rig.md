# Multi-Harness Rig Control Plane (`v6.3.0`)

`core/scripts/rig-runner.py` provides a lightweight SQLite-backed control plane for coordinating specialized workers across heterogeneous AI harnesses (`claude`, `codex`, `cursor`, `antigravity`, `gemini`) under explicit budget ceilings and scoped directory ownership.

## Architecture

- **Declarative Rig Spec**: `core/policies/rig.example.yaml` declares worker roles, harness targets, directory write scopes, presets (`core-10`, `architect`, `review`), and `max_total_usd` / per-worker `max_usd` budgets.
- **Persistent State (`.agent/rig-state.db`)**: Pure-stdlib SQLite storage tracks three tables (`rig_runs`, `rig_workers`, `rig_decisions`) so interrupted runs and coordinator verdicts survive session restarts.
- **Safety Invariants**: `validate_rig_config` fails closed if worker budgets exceed `budget.max_total_usd`, non-finite numbers appear, `scope` traverses parent directories (`..`) or absolute paths, unknown roles are specified, or unsupported harness slugs are configured.
- **Scope Boundary**: `rig-runner.py` is a deterministic control-plane planner and SQLite audit ledger; live worker subprocess spawning is intentionally kept external to avoid uncontained multi-agent execution side effects.

## Quick Commands

```bash
python core/scripts/rig-runner.py validate --rig core/policies/rig.example.yaml
python core/scripts/rig-runner.py plan --rig core/policies/rig.example.yaml --db .agent/rig-state.db --run-id demo-01
python core/scripts/rig-runner.py status --db .agent/rig-state.db --run-id demo-01
python core/scripts/rig-runner.py record-decision --db .agent/rig-state.db --run-id demo-01 --verdict approved --rationale "All gates pass"
```
