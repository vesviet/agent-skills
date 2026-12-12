---
name: incremental-implementation
description: Use when shipping features, refactors, or migrations in thin vertical slices with feature flags and rollback defaults; not big-bang rewrites.
version: "1.0.0"
allowed-tools: [read_file, write_file, edit_file, create_file, search_code, run_tests, run_linter, run_build, execute_command]
owners:
  primary: [technical-lead, backend-developer, frontend-developer]
  supporting: [devops-engineer, qa-engineer, product-manager]
---

# Incremental Implementation

Use this skill for all feature delivery. Break work into vertical slices that deliver independent user value, each behind a feature flag with a tested rollback path.

## When to Use

- All new feature development
- Refactoring existing systems
- Migrations (schema, API, infrastructure)
- Any change with blast radius > 1 service

## Core Rules

- **Vertical Slices**: Each slice delivers end-to-end user value (UI → API → DB)
- **Slice Size**: ≤400 lines diff; single context window
- **Feature Flags**: Every user-visible slice has flag, kill-switch, rollout plan
- **Safe Defaults**: Flag OFF by default; explicit opt-in per environment
- **Rollback-Friendly**: Expand-Contract pattern for breaking changes
- **No Big Bang**: Zero slices deployed without flag control

## Suggested Process

### 1. Decompose into Vertical Slices

```
Feature: "User Profile Management"

Slice 1: Read profile (GET /api/users/me)
  - UI: Profile card component
  - API: GET endpoint with auth
  - DB: No schema change (reads existing)
  - Flag: profile-read (default: ON for internal)

Slice 2: Update profile (PATCH /api/users/me)
  - UI: Edit form with validation
  - API: PATCH endpoint with validation
  - DB: No schema change
  - Flag: profile-write (default: OFF)

Slice 3: Avatar upload
  - UI: Dropzone + preview
  - API: POST /api/users/me/avatar
  - DB: Add avatar_url column (Expand phase)
  - Flag: profile-avatar (default: OFF)

Slice 4: Profile visibility settings
  - UI: Privacy toggles
  - API: PATCH /api/users/me/visibility
  - DB: Add visibility enum column
  - Flag: profile-visibility (default: OFF)
```

### 2. Define Feature Flags

```typescript
// lib/flags.ts
export const flags = {
  "profile-read": {
    default: true,
    rollout: ["internal", "canary-5%", "canary-25%", "GA"],
    cleanupTarget: "2026-12-31",
    killSwitch: "profile-read-kill",
  },
  "profile-write": {
    default: false,
    rollout: ["internal", "canary-10%", "GA"],
    cleanupTarget: "2026-12-31",
    killSwitch: "profile-write-kill",
  },
};
```

### 3. Implement with Expand-Contract

For breaking changes (e.g., avatar_url column):

```sql
-- PHASE 1: EXPAND (add new, keep old)
ALTER TABLE users ADD COLUMN avatar_url TEXT;
-- App writes to BOTH avatar_url and legacy_avatar

-- PHASE 2: MIGRATE (backfill, switch reads)
UPDATE users SET avatar_url = legacy_avatar WHERE avatar_url IS NULL;
-- App reads from avatar_url (with fallback)

-- PHASE 3: CONTRACT (remove old)
ALTER TABLE users DROP COLUMN legacy_avatar;
-- Flag cleanup: remove profile-avatar flag after CONTRACT
```

### 4. Gate Each Slice

| Gate | Criteria |
|---|---|
| **Gate 1: Spec Freeze** | API contract validated; flag defined |
| **Gate 2: Red Test** | Failing test in sandbox for slice behavior |
| **Gate 3: Green Impl** | Implementation passes all tests in sandbox |
| **Gate 4: Mutation + Blast** | Mutation ≥75%; blast radius assessed |

### 5. Rollout & Monitor

```bash
# Canary rollout
./scripts/rollout-flag.sh profile-write canary-10%

# Monitor
watch -n 10 'curl -s /health/ready | jq .flags.profile-write'

# Kill switch (instant)
./scripts/kill-flag.sh profile-write
```

## Checklist

- [ ] Feature decomposed into vertical slices (≤400 lines each)
- [ ] Each slice has feature flag with default, rollout stages, cleanup target
- [ ] Expand-Contract migration script for every schema/API change
- [ ] Four gates defined and enforced per slice
- [ ] Kill-switch tested and documented
- [ ] Rollback procedure documented and rehearsed
- [ ] Flag cleanup target (ISO 8601) set and tracked

## Common Rationalizations

| Rationalization Thought | Reality |
|---|---|
| "This feature is too small for flags" | Small features still break; flags cost nothing |
| "We'll deploy all slices together" | Coupled deployment = coupled failure; deploy independently |
| "Rollback is just `git revert`" | Schema migrations need Expand-Contract; DB rollback ≠ code rollback |
| "Feature flags are technical debt" | Flags with cleanup targets are governance; untracked flags are debt |

## Red Flags

- Slice > 400 lines diff
- User-visible slice without feature flag
- Flag without kill-switch or cleanup target
- Big-bang deployment (multiple slices at once)
- No Expand-Contract for breaking changes
- Rollback not tested in staging

## Failure Modes

- **Flag Proliferation**: Flags accumulate without cleanup. Mitigation: Cleanup target enforced; flag registry audited quarterly.
- **Horizontal Slicing**: DB → API → UI layers deployed separately. Mitigation: Enforce vertical slices; reject horizontal plans.
- **Coupled Flags**: Flag A depends on Flag B. Mitigation: Independent flags; shared state explicit in spec.

## Security Guardrails (OWASP ASI)

- **ASI01 Goal Hijack**: Feature flag used to bypass security. Mitigation: Security-sensitive flags require security-engineer approval.
- **ASI05 RCE Guard**: Rollback scripts run in sandbox. Mitigation: Migration scripts execute in Tier 2 sandbox.
- **ASI08 Cascading Failures**: Flag kill causes downstream errors. Mitigation: Blast radius matrix per flag; graceful degradation.

## Related Skills

- **doubt-driven-development**: Apply doubt to slice decomposition
- **constraint-driven-development**: Constraints enforce slice size and flags
- **source-driven-development**: Verify rollback patterns from official sources
- **plan-technical-delivery**: Map slices to milestone gates
- **agent-quality-gate**: Validate slice gates

## Output Contracts

- **`contracts/schemas/technical-delivery-plan.json`** — Vertical slice decomposition, feature flag rollout, and gates
- **`contracts/schemas/implementation-result.json`** — Per-slice implementation proof, flag status, and rollback verification

## References

- See `references/testing-patterns.md` for red/green test patterns
- See `references/definition-of-done.md` for slice acceptance criteria
- See `core/policies/execution-sandbox.md` for sandbox tiers
- See `references/orchestration-patterns.md` for slice delegation and [`refactor-legacy-code` 7-Rung YAGNI Ladder](../refactor-legacy-code/references/strangler-fig-seams-and-characterization-tests.md) for minimal-diff discipline (`lite`/`full`/`ultra`)