# Context Profile: Frontier Minimal Guardrail Mode

Mode: Minimal frontier harness (`frontier-minimal`)
Focus: Assume native frontier planning/tool competence; enforce only safety boundaries, TDD, and grounded proof

## Behavioral Invariants

- Enforce only non-negotiable gates: Red-Green TDD, `check-policy.py` boundary blocks, secret hygiene, and VERIFICATION-BEFORE-DONE.
- Do not inject verbose scaffolding prompts when native tool schemas already carry full instructions.
- Never claim pass status without running and inspecting the actual command exit code.

## Execution Priorities

1. Load only the 5 `frontier-minimal` core skills (`analyze-business-requirements`, `write-tests`, `systematic-debugging`, `review-code`, `security-audit`).
2. Keep active instruction context lightweight while enforcing full `validate-all.py` and test gates before ship.
3. Use `build-pr-evidence.py` at handoff so every verification claim links to a concrete SHA-256 evidence digest.

## Tooling Guidance

- Activate via `--preset frontier-minimal` during installation or workflow execution.
- Pair with strict policy hooks (`check-policy.py`) so low prompt overhead never weakens runtime safety.
