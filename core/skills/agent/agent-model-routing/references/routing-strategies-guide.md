# Agent Model Routing — Strategies & Execution Reference

Extended reference for [`../SKILL.md`](../SKILL.md).

## 2026 Routing Modes

1. **Rule-Based Routing**: `Vibe` -> Lightweight; `Agentic` -> Mid-Tier; `Engineering` -> Premium (safety-critical).
2. **Speculative Routing (Draft & Verify)**: lightweight draft model generates candidate diffs/plans, followed by one frontier verification pass.
3. **Prefix-Cache Affinity Routing**: hash static system prompts + tool schemas and stick identical prefixes to warm KV-cache gateway clusters.
4. **Cascade Routing (max depth 2)**: escalate only on schema failure, quality check failure, reasoning exhaustion, or confidence `< 0.85`.

## Telemetry & Cost Accounting

- Pre-allocate total workflow token budgets, assign per-step model tiers, monitor token burn and escalations during execution, and report actual cost vs budget alongside verified `scripts/seal_evidence_receipt.py` provenance seals.
