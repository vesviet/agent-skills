---
name: doubt-driven-development
description: "Apply structured doubt to high-stakes decisions: claim → extract → doubt → reconcile → stop. Use when stakes are high (prod, security, irreversible), code is unfamiliar, or confident output is cheaper to verify than to fix."
version: "1.0.0"
allowed-tools: [read_file, write_file, edit_file, create_file, search_code, run_tests, execute_command]
owners:
  primary: [security-engineer, reviewer]
  supporting: [technical-lead, backend-developer, frontend-developer]
---

# Doubt-Driven Development

Use this skill when a decision carries high cost of error — production deployments, security boundaries, irreversible schema changes, or unfamiliar codebases. It forces explicit verification before commitment.

## When to Use

- High-stakes changes: production, security, data migrations, irreversible ops
- Unfamiliar codebase or framework (new language, library, legacy system)
- Confident output exists but verification is cheaper than rollback
- Cross-model escalation authorized by user for critical decisions

## Core Rules

- **CLAIM**: State the proposed action or decision explicitly with acceptance criteria
- **EXTRACT**: Pull exact evidence — file paths, line numbers, docs URLs, test results
- **DOUBT**: Challenge the claim with adversarial questions; assume it is wrong
- **RECONCILE**: Resolve each doubt with evidence or modify the claim
- **STOP**: Do not proceed until all doubts are resolved or explicitly accepted as risk

### Cross-Model Escalation (Optional, User-Authorized)

For decisions where internal doubt cannot be resolved:
1. Present claim + evidence + unresolved doubts to a different model
2. Compare reasoning traces; flag contradictions
3. User makes final call with full context

## Suggested Process

### 1. CLAIM — Define the Decision

Write a structured claim:
```
Claim: "Migrate auth from JWT to PASETO v4 for all services"
Acceptance Criteria:
  - All integration tests pass
  - Zero-downtime rollout via feature flag
  - Rollback tested and documented
Stakes: HIGH (auth affects all users, rollback complex)
```

### 2. EXTRACT — Gather Evidence

Collect verifiable artifacts:
- File paths with line numbers: `services/auth/middleware.ts:45-67`
- Documentation URLs: `https://paseto.io/docs/v4/migration`
- Test results: `pytest tests/auth/ -v --tb=short`
- Benchmarks: `k6 run scripts/auth-benchmark.js`

### 3. DOUBT — Adversarial Challenge

Generate doubts systematically:
| Doubt | Category | Severity |
|-------|----------|----------|
| "Does PASETO v4 support our current key rotation?" | Compatibility | HIGH |
| "Are all client SDKs updated?" | Dependencies | HIGH |
| "What if the migration script fails mid-run?" | Rollback | CRITICAL |
| "Have we load-tested the new token validation?" | Performance | MEDIUM |

### 4. RECONCILE — Resolve or Accept

For each doubt:
- **Resolve**: Provide evidence (test, doc, benchmark) that answers it
- **Mitigate**: Add safeguard (feature flag, canary, rollback script)
- **Accept**: Document as known risk with owner and monitoring

### 5. STOP / PROCEED

- All CRITICAL/HIGH doubts resolved → PROCEED
- Any CRITICAL doubt unresolved → STOP, escalate to user
- Remaining MEDIUM/LOW doubts → Document in risk register

## Checklist

- [ ] Claim written with explicit acceptance criteria and stakes level
- [ ] Evidence extracted with file paths, URLs, test commands
- [ ] Doubts generated covering: compatibility, dependencies, rollback, performance, security
- [ ] Each doubt tagged with severity (CRITICAL/HIGH/MEDIUM/LOW)
- [ ] All CRITICAL/HIGH doubts resolved with evidence
- [ ] Remaining doubts documented in risk register with owner
- [ ] Cross-model escalation used if authorized and needed
- [ ] Final decision recorded with rationale

## Common Rationalizations

| Rationalization | Reality |
|---|---|
| "This is standard practice, no need to doubt" | Standard practices cause incidents when context differs; verify for your stack |
| "We'll catch issues in staging" | Staging rarely mirrors prod traffic/entropy; doubt before deploy |
| "The library is popular, it must work" | Popularity ≠ correctness for your use case; test your integration |
| "We don't have time for this process" | Rollback time > doubt time; one prevented incident pays for 100 doubt cycles |

## Red Flags

- Proceeding with CRITICAL doubts unresolved
- No evidence extracted (only assumptions)
- Doubts generated but not tracked to resolution
- Cross-model escalation used without user authorization
- Stakes level not explicitly declared

## Failure Modes

- **False Confidence**: Claim passes doubt phase but misses systemic risk. Mitigation: Include "unknown unknowns" doubt — what haven't we considered?
- **Analysis Paralysis**: Too many LOW doubts block progress. Mitigation: Time-box doubt phase; batch LOW doubts for post-deploy monitoring.
- **Escalation Abuse**: Cross-model used for every decision. Mitigation: Require explicit user authorization; log every escalation.

## Security Guardrails (OWASP ASI)

- **ASI01 Goal Hijack**: Doubt process itself must not be subverted to approve unsafe actions. Mitigation: Doubt template is immutable; only evidence resolves doubts.
- **ASI03 Identity & Privilege Abuse**: Only authorized roles can accept unresolved CRITICAL doubts. Mitigation: Check `action-boundaries.yaml` for `accept-risk` permission.
- **ASI05 RCE Guard**: Verification commands run in appropriate sandbox tier. Mitigation: Map verification to `core/policies/execution-sandbox.md`.

## Related Skills

- **constraint-driven-development**: Define quality bars and constraints upfront
- **source-driven-development**: Ground decisions in verified sources
- **incremental-implementation**: Deliver in thin vertical slices with rollback
- **plan-technical-delivery**: Structure delivery with milestone gates
- **agent-quality-gate**: Validate phase exits with evidence

## Output Contracts

When doubt process completes, emit:
- **`contracts/schemas/assumptions-ledger.json`** — Claim, evidence, doubts, resolutions, and risk acceptance
- **`contracts/schemas/adr-spec.json`** — Architectural decision record when doubt gates a high-stakes choice

## References

- See `references/testing-patterns.md` for verification test patterns
- See `references/security-checklist.md` for security doubt categories
- See `references/definition-of-done.md` for acceptance criteria standards