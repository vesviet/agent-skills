---
description: Synthesize trace forensics into HITL-reviewed harness improvement proposals without unguarded auto-mutation
---

# Evolve Harness from Trace Evidence

Execute closed-loop trace-to-proposal analysis:

1. Run `python core/scripts/evolve-harness.py analyze` on local `.agent/traces/` JSONL spans to surface recurring tool failures, high-latency hooks, or policy blocks.
2. Generate an inspectable `evolution-proposal.json` via `python core/scripts/evolve-harness.py propose`.
3. Validate safety invariants with `python core/scripts/evolve-harness.py verify` (blocking `eval`, `exec`, `shell=True`, or `ALWAYS_DENIED` policy weakening).
4. Present the ranked proposals to a human reviewer for explicit HITL approval before applying any change.
