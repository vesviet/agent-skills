---
description: Run deterministic unit, integration, contract, and validator verification suites
---

# Run Verification & Tests

Execute local deterministic quality checks:

1. Adopt `@sdet` (`sdet`) and load `write-tests` + `agent-quality-gate`.
2. Run repository unit/integration tests, contract validators (`core/scripts/validate-all.py`), and `check-policy.py` benchmarks where applicable.
3. Compress verbose test stdout using `core/scripts/compress-tool-output.py` when summarizing high-volume suites while keeping full raw failure traces.
4. Emit `test-report.json` matching `core/contracts/schemas/test-report.json` with 0 skipped assertions or relaxed checks.
