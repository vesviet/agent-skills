# Scope-Freeze & Runaway Loop Circuit-Breaker Guide

## 1. Scope Freeze (`freeze` / `unfreeze`)

When debugging or fixing surgical defects, agents frequently wander into adjacent clean modules and cause cross-cutting regressions.
- **Declare Allowed Prefixes**: Before mutating files, lock write scope to explicit path prefixes (e.g., `core/skills/agent/`, `tests/test_wave2.py`).
- **Pre-Commit Enforcement**: Validate all modified paths with `python core/skills/agent/agent-tool-orchestration/scripts/check_scope_freeze.py check-scope --allow core/skills/agent/ --files ...` before advancing to review.

## 2. Runaway Loop Circuit-Breaker (Ralph-Loop Safety)

Autonomous multi-turn repair loops must converge deterministically instead of burning tokens endlessly:
- **Three-Strikes Rule**: If three consecutive attempts against the same failure/target fail without reducing error count, **HALT** automated retries (`action = "halt_simplify_or_escalate"`), record the failure root cause, simplify or escalate to human review.
- **Total Attempt Ceiling**: Cap unattended loop rounds at `max_total_attempts = 12` unless explicitly extended under approved budget.
- **Idempotent Checkpoint Recovery**: Persist state and attempted hypotheses on disk (`compact-working-state.json`) before spawning or resuming background workers so interrupted runs resume cleanly without duplicate tasks.
