# Agent Quality Gate — Execution Checklist Reference

Extended reference for [`../SKILL.md`](../SKILL.md).

## Gate Identification & Execution Protocol

1. **Identify Applicable Gates**: validators, linters, unit/integration tests, AI evals, trajectory DAG checks, OTel trace assertions, database query-count guards, Pact Broker contracts, schema diffs.
2. **Match Risk Tier**: narrow checks for isolated docs/tests; T1–T3 trust tiers + adversarial diff review for AI-generated diffs; preserved behavior + blast-radius checks for bug fixes.
3. **Failure Triage**: isolate introduced vs pre-existing regressions, identify root cause (N+1 loops, judge disagreement, broken contract), fix and re-verify before phase exit.
4. **Report Evidence**: publish exact commands, pass/fail counts, skipped checks, explicit `Unverified scope`, residual risk, and Advance/Rework/Escalate decision.
