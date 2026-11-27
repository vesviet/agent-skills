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
