---
name: refactor-legacy-code
description: Refactor legacy modules safely using Strangler Fig seams, characterization tests, dependency-inversion decoupling, and small verifiable commits without mixing behavior changes. Use when splitting monolithic files, isolating global state or external dependencies, or migrating legacy patterns cleanly.
version: 1.0.0
allowed-tools: ['read_file', 'write_file', 'edit_file', 'create_file', 'search_code', 'run_tests', 'run_linter', 'run_build']
---

# Refactor Legacy Code

Use this skill when restructuring existing code, breaking monoliths via Strangler Fig seams, or decouple legacy modules while guaranteeing 100% behavioral preservation.

## When to Use

- extracting pure domain logic from bloated controllers, singletons, or god classes
- writing golden characterization tests before altering untested legacy behavior
- executing safe incremental Strangler Fig migrations or Expand-Contract interface swaps
- isolating static globals, clock calls, or side effects behind injectable seams

## Core Rules

- **Strict Behavior-Preservation Separation**: Never mix structural refactoring with bug fixes or new feature logic in the same diff — land behavior changes in an independent PR/slice before or after cleanup.
- **Characterization Safety Net First**: Before moving or splitting untested code, pin current observed outputs (including edge cases and quirk behavior) in characterization tests and confirm green baseline exit code 0.
- **Seam-Driven Extraction**: Extract time (`Clock`), randomness, filesystem, and network/DB adapters behind thin parameter/constructor interfaces before reorganizing business flow.
- **Smallest Reversibly Verifiable Steps**: Proceed in atomic steps (`rename -> extract pure helper -> introduce interface seam -> swap caller -> delete dead code`), running target tests after each step.
- **Contract Parity Under Refactors**: When refactoring touches HTTP, gRPC, or event serializers, assert byte/JSON schema parity against golden fixtures and run `check_refactor_blast_radius.py`.

## Suggested Process

### 1. Map Callers & Freeze Behavioral Baseline
Use skill: `navigate-service`. Locate every caller, global state dependency, and external side effect touching the target module.

### 2. Write Characterization Tests
Pin current external inputs -> outputs and side effects (database rows, emitted events, error codes) BEFORE editing production code.

### 3. Introduce Seams & Extract Pure Core
Isolate side effects (clock, UUID, HTTP, SQL) via explicit dependencies so core decision logic becomes deterministic and fast to test.

### 4. Reorganize, Verify Parity & Prune Dead Code
Move extracted units cleanly, run full unit/contract tests + `check_refactor_blast_radius.py`, and remove obsolete shims only after all callers migrate.

## Checklist

- [ ] target scope separated strictly from feature changes or opportunistic bug fixes
- [ ] all callers and shared side effects mapped via `navigate-service`
- [ ] characterization tests authored and green BEFORE structural edits
- [ ] global state / clock / I/O isolated behind explicit seams
- [ ] API/event wire formats verified unchanged via contract/golden fixtures
- [ ] full tests and linters rerun cleanly after final dead-code cleanup

## Red Flags

| Rationalization Thought | Reality & Risk | Positive Corrective Action |
| :--- | :--- | :--- |
| "I noticed a small logic bug mid-refactor — let me fix it in the same commit." | Masks behavior regressions and makes bisecting/reverting impossible. | Preserve exact legacy behavior now; log and fix the bug in its own slice. |
| "This function is obvious, no need for characterization tests first." | Subtle caller-dependent edge cases break silently when moving branches. | Write characterization tests locking current outputs before moving code. |
| "Refactor the whole 15-file subsystem at once so types line up." | Unreviewable mega-diff introduces hidden N+1 queries or race regressions. | Work in small single-responsibility slices, testing after every move. |
| "Delete legacy wrappers immediately before checking dynamic callers." | Breaks reflection, webhook routes, or external consumers still calling old path. | Search callers + runtime metrics and retire shims in a clean final commit. |

## Output Contracts

When refactoring spans multiple slices or cross-role boundaries, emit:

- **`contracts/schemas/implementation-result.json`** capturing changed vs preserved behavior, characterization tests added, and blast-radius metrics.

## Common Rationalizations

| Rationalization | Reality |
|---|---|
| "This is simple, I don't need a spec" | Simple tasks don't need long specs, but they still need acceptance criteria. |
| "I'll write the spec after I code it" | That's documentation, not specification. The spec's value is forcing clarity before code. |
| "Planning is overhead" | Spec-driven development prevents rework; thin vertical slices deliver value faster. |
| "I can skip the verification checklist" | Verification checklists are mandatory gates, not optional suggestions. |
| "Good enough to ship without tests" | Mutation score ≥75% and blast radius verification required per Gate 4. |

## Failure Modes

- **Silent semantic drift**: subtle ordering/rounding changes alter billing or auth outcomes. Mitigation: pin outputs with characterization golden assertions before editing.
- **Scope creep mega-PR**: opportunistic cleanup pulls 30 unrelated files into diff. Mitigation: enforce file blast-radius budget (`check_refactor_blast_radius.py`).
- **Deleted seam breaks reflection caller**: dynamic/cron caller missed by static type check. Mitigation: grep config, cron, and DI bindings before pruning shims.

## Security Guardrails (OWASP ASI)

- **ASI03 Identity & Privilege Abuse**: never bypass or relocate auth checks downward without re-verifying every caller preserves authorization invariants.
- **ASI05 RCE Guard**: never refactor explicit static dispatch into dynamic `eval`/`getattr` lookup tables.
- **ASI09 Human-Agent Trust Exploitation**: surface behavior-altering bugs noticed during refactoring instead of fixing them silently under a "refactor" label.

## Related Skills

- **navigate-service**: Map callers, entrypoints, and blast radius before editing
- **write-tests**: Author characterization and contract-parity suites
- **review-code**: Validate zero behavioral drift and clean architecture boundaries
- **commit-code**: Package small atomic refactor steps cleanly
- Companion reference: [`references/strangler-fig-seams-and-characterization-tests.md`](references/strangler-fig-seams-and-characterization-tests.md)
- Companion example: [`examples/characterization-test-seam-extraction.py`](examples/characterization-test-seam-extraction.py)