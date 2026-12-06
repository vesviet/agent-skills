# Definition of Done

Project-wide standing quality bar — every deliverable must satisfy these criteria before being marked complete.

## Universal Criteria (All Roles)

- [ ] **Spec Exists**: Written requirements/acceptance criteria exist and are linked
- [ ] **Tests Pass**: All unit, integration, and contract tests pass in CI
- [ ] **Lint Clean**: Zero linter errors (warnings allowed only with documented justification)
- [ ] **Type Safe**: Static type checking passes (TypeScript strict, mypy, go vet, etc.)
- [ ] **Security Scan**: No critical/high vulnerabilities in dependencies (Snyk/OWASP/Trivy)
- [ ] **Mutation Score**: ≥75% on changed logic (Stryker/mutmut/go-mutesting)
- [ ] **Contract Valid**: All A2A/API contracts validate against schemas
- [ ] **Docs Updated**: README, CHANGELOG, and relevant docs reflect changes
- [ ] **No Secrets**: Zero hardcoded secrets, tokens, or credentials in diff
- [ ] **Rollback Plan**: Feature flag with kill-switch and ISO 8601 cleanup target

## Role-Specific Additions

### Technical Lead / Architect
- [ ] ADR recorded for architectural decisions
- [ ] Blast radius matrix documented for all slices
- [ ] Migration scripts reviewed (Expand-Contract pattern)

### Backend Engineer
- [ ] OpenAPI 3.1 / Protobuf schema frozen and validated
- [ ] Database migrations tested forward and backward
- [ ] Load test baseline established for new endpoints

### Frontend Engineer
- [ ] WCAG 2.2 AA compliance verified (axe-core, manual keyboard test)
- [ ] Core Web Vitals: LCP < 2.5s, INP < 200ms, CLS < 0.1
- [ ] Visual regression tests pass (Chromatic/Percy)

### Security Engineer
- [ ] Threat model updated for new attack surface
- [ ] OWASP ASI/ASVS checklist completed
- [ ] SBOM generated and signed

### DevOps / Platform
- [ ] Liveness/readiness probes return 200 within 5s
- [ ] Resource requests/limits set (CPU, memory, /dev/shm for AI)
- [ ] GitOps manifests applied and reconciled (ArgoCD/Flux)

### QA Engineer
- [ ] Test report emitted: `contracts/schemas/test-report.json`
- [ ] Coverage ≥80% on new code (line + branch)
- [ ] Pressure scenario evals pass for affected skills

## Anti-Patterns (Never Accept)

- "I'll fix the lint warning later" → Fix now or add justified `// eslint-disable` with ticket ref
- "Tests are flaky, ignoring for now" → Fix flakiness or delete test
- "Deploy without rollback" → Blocked until feature flag + cleanup date exist
- "Security review next sprint" → Threat model required before merge

## References
- `references/testing-patterns.md` — test structure and naming conventions
- `references/security-checklist.md` — OWASP ASI/ASVS mapping
- `references/performance-checklist.md` — Core Web Vitals and backend targets
- `core/policies/action-boundaries.yaml` — role-based permission gates