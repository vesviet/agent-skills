# Strangler Fig Seams & Characterization Testing Guide

Normative reference for `refactor-legacy-code`: Working Effectively with Legacy Code seam patterns, golden-master pinning, and blast-radius bounds.

## 1. Characterization Testing Protocol

Unlike feature TDD (which specifies *desired* behavior), a characterization test records *actual* current behavior of a legacy unit before any edits:

1. Invoke target function across representative nominal + boundary + null inputs (including odd legacy rounding or status quirks).
2. Assert exact outputs/side effects and run the suite to confirm 100% baseline PASS.
3. Freeze assertions until structural extraction is complete; never alter assertion expectations mid-refactor.

## 2. Three Primary Seam Techniques

- **Parameter / Clock Seam**: Inject `now_fn` / `Clock` instead of calling `datetime.now()` inside pricing or expiration logic.
- **Adapter Interface Seam**: Wrap legacy raw SQL / HTTP calls behind a minimal repository/client protocol so domain calculation becomes pure and memory-testable.
- **Strangler Fig Facade**: Route new callers through `v2` clean module while keeping `v1` delegating through an adapter until 100% caller cutover is verified.

## 3. Minimal-Diff Discipline (7-Rung YAGNI Ladder & Scope Modes)

Trace the real execution flow first, hold explicit requirements as the hard floor, and **stop at the earliest rung** that satisfies all requirements cleanly:

1. **YAGNI**: Drop speculative hooks, flags, or future-proofing not requested by the ticket.
2. **Reuse**: Call an existing repo helper, validator, or type rather than writing a duplicate.
3. **Standard Library**: Prefer built-in runtime/stdlib utilities over new dependencies.
4. **Native Platform**: Use SQL/HTML/CSS/runtime primitives before custom wrappers.
5. **Local Helper**: Extract a small private function only at 2+ concrete call sites or real complexity.
6. **Seam Extraction**: Introduce a Clock/IO/Repo seam solely to enable deterministic testing or Strangler cutover.
7. **New Abstraction**: Add a class/module/interface boundary *only* when rungs 1–6 fail correctness or isolation.

**Scope Modes** (`lite` | `full` [default] | `ultra`):
- **`lite`**: Reuse/extend inline without renaming or touching neighboring modules.
- **`full`**: Apply rungs 1–7 strictly along caller flow; freeze scope via characterization tests.
- **`ultra`**: Zero new files/deps; inline surgical patch preserving wire format byte-for-byte.
