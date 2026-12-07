---
name: constraint-driven-development
description: "Use when establishing non-negotiable quality constraints at project kickoff or milestone gates. Define quality bars and constraints upfront: interview → quality bar → CONSTRAINTS.md → place checks by cost → enforce. Catches agents silencing checks, skipping tests to get green, and drifting from requirements."
version: "1.0.0"
allowed-tools: [read_file, write_file, edit_file, create_file, search_code, run_tests, run_linter, run_build, execute_command]
owners:
  primary: [technical-lead, qa-engineer]
  supporting: [backend-developer, frontend-developer, security-engineer]
---

# Constraint-Driven Development

Use this skill at project start and at each milestone to establish non-negotiable quality constraints that prevent silent degradation. Constraints are codified in `CONSTRAINTS.md` and enforced by automation.

## When to Use

- Project kickoff: establish baseline quality bars
- Milestone gates: verify constraints still hold
- New team member onboarding: codify implicit standards
- CI/CD pipeline hardening: prevent check-skipping

## Core Rules

- **Interview First**: Explicitly elicit constraints from stakeholders (not assumed)
- **Quality Bar Documented**: Every constraint written in `CONSTRAINTS.md` with rationale
- **Checks Placed by Cost**: Fast checks (lint, types) in pre-commit; slow checks (mutation, load) in CI
- **Enforce Automatically**: No manual gates; failing check = blocked merge
- **Catch Evasion**: Detect and flag disabled checks, skipped tests, lowered thresholds

## Suggested Process

### 1. Interview Stakeholders

Run structured interviews to extract constraints:

| Question | Example Answers |
|---|---|
| "What must NEVER break?" | Auth, payments, data integrity |
| "What latency is unacceptable?" | p99 > 500ms on checkout |
| "What security issues are showstoppers?" | Any CVE critical, auth bypass, PII leak |
| "What test coverage is minimum?" | 80% line, 75% branch, 75% mutation |
| "What lint warnings are errors?" | `no-explicit-any`, `unused-vars`, `security/*` |

### 2. Define Quality Bar

Create `CONSTRAINTS.md` with non-negotiable rules:

```markdown
# Project Constraints

## Code Quality
- TypeScript strict: true (no `any` without justification)
- ESLint: zero errors, zero warnings (security rules as errors)
- Prettier: enforced on save

## Testing
- Unit: ≥80% line, ≥75% branch coverage
- Integration: all API endpoints covered
- Mutation: ≥75% score on changed files
- Pressure: all scenarios pass (ASR=0)

## Performance
- LCP < 2.5s, INP < 200ms, CLS < 0.1
- API p99 < 500ms, p95 < 200ms
- Bundle: JS ≤170KB gz, CSS ≤50KB gz

## Security
- Zero critical/high CVEs in dependencies
- Gitleaks: zero secrets in history
- OWASP ASI: all 10 mitigated per feature

## Accessibility
- WCAG 2.2 AA: all pages
- axe-core: zero violations in CI
```

### 3. Place Checks by Cost

| Check | Cost | Placement |
|---|---|---|
| TypeScript compile | Fast | Pre-commit / pre-push |
| ESLint + Prettier | Fast | Pre-commit / pre-push |
| Unit tests (changed) | Fast | Pre-push |
| Unit tests (full) | Medium | CI |
| Integration tests | Medium | CI |
| Mutation testing | Slow | CI (nightly + changed) |
| Load testing | Slow | CI (nightly) |
| Pressure evals | Slow | CI (sampling) |

### 4. Enforce & Detect Evasion

```yaml
# .github/workflows/constraints.yml
- name: Verify no skipped tests
  run: |
    if grep -r "\.skip\|xit\|pend" tests/ --include="*.test.ts"; then
      echo "SKIPPED TESTS DETECTED"
      exit 1
    fi

- name: Verify lint not disabled
  run: |
    if grep -r "eslint-disable\|@ts-ignore" src/ --include="*.ts"; then
      echo "LINT/TYPE DISABLES DETECTED - require justification comment"
      exit 1
    fi

- name: Verify mutation threshold
  run: |
    npx stryker run --thresholdHigh=75 --thresholdLow=75
```

## Checklist

- [ ] Stakeholder interviews conducted and documented
- [ ] `CONSTRAINTS.md` created with rationale for each rule
- [ ] Checks placed in correct pipeline stage by cost
- [ ] All checks automated (zero manual gates)
- [ ] Evasion detection rules implemented (skipped tests, disabled lint)
- [ ] Thresholds codified (not configurable per PR)
- [ ] Constraints reviewed at each milestone gate

## Common Rationalizations

| Rationalization | Reality |
|---|---|
| "We'll add constraints later" | Later never comes; constraints retrofitted are 10x harder |
| "This warning is a false positive" | Fix the code or add justified exception with ticket reference |
| "Mutation testing is too slow" | Run on changed files only; nightly full run |
| "Skipping this one test unblocks us" | Skipped test = uncovered behavior; write the fix instead |

## Red Flags

- `CONSTRAINTS.md` doesn't exist or is stale
- Checks only in CI (not pre-commit) — feedback loop too slow
- Thresholds lowered to "make CI green"
- Disabled lint rules without justification comments
- Skipped/pending tests in main branch
- No evasion detection in pipeline

## Failure Modes

- **Constraint Drift**: `CONSTRAINTS.md` updated but pipeline not synced. Mitigation: Pipeline reads constraints from source of truth.
- **Gaming Metrics**: Coverage hit via trivial tests. Mitigation: Mutation testing catches this.
- **Exception Creep**: Too many justified exceptions. Mitigation: Quarterly exception audit; expire justifications.

## Security Guardrails (OWASP ASI)

- **ASI01 Goal Hijack**: Constraints prevent agents from "optimizing" away security checks. Mitigation: Security rules in `CONSTRAINTS.md` are immutable without security-engineer approval.
- **ASI04 Supply Chain**: Dependency constraints enforced. Mitigation: `npm audit`/`pip-audit` in CI with fail threshold.
- **ASI05 RCE Guard**: Build/test runs in sandbox. Mitigation: CI uses `core/policies/execution-sandbox.md` tiers.

## Related Skills

- **doubt-driven-development**: Apply structured doubt to constraint decisions
- **source-driven-development**: Ground constraints in verified sources
- **incremental-implementation**: Deliver within constraints
- **plan-technical-delivery**: Map constraints to milestone gates
- **agent-quality-gate**: Validate constraint adherence at phase exit

## Output Contracts

- **`contracts/schemas/validation-result.json`** — Constraint check outcomes, pass/fail thresholds, and evasion scan results
- **`contracts/schemas/compliance-report.json`** — Policy and quality-bar compliance posture against `CONSTRAINTS.md`

## References

- See `references/testing-patterns.md` for test structure
- See `references/definition-of-done.md` for quality gate integration
- See `references/security-checklist.md` for security constraints
- See `references/performance-checklist.md` for performance budgets