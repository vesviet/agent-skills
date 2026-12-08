---
name: review-service
description: Review an entire service for release readiness, evaluating code, contracts, data migrations, dependencies, operational exposure, SLO budgets, and rollout safety. Use when conducting full-service audits, production-readiness reviews, pre-release hardening, or broad release verification.
version: 1.0.0
allowed-tools: [read_file, search_code, run_tests, run_linter]
---

# Review Service

Use this skill for an end-to-end service review, not a narrow code diff.

See `references/review-service-patterns.md` for review artifact, output format, extended process, and adaptation notes.

## When to Use

- full-service release-readiness audit
- pre-release hardening
- broad review across code, contracts, deps, rollout, docs
- production-readiness check

## Core Rules

- decide whether the service is ready to ship, not only whether code looks clean
- map the service boundary before judging release risk
- check code, contracts, data, dependencies, operations, and documentation together
- fix clear local issues when that is in scope
- escalate decisions that require product, architecture, security, or operational ownership
- **SLO-RELEASE-GATE**: Before marking a service release-ready, verify: SLO dashboards show no active burn-rate alerts, error budget remaining for the month is above the team's minimum threshold, and P99 latency is within the service's SLO. A release that depletes remaining error budget requires explicit SRE sign-off.
- **SBOM-IN-RELEASE**: Attach the current SBOM (CycloneDX 1.6 or SPDX format) to the release artifact; verify no new Critical/High CVEs were introduced since the last release using Dependency-Track, Grype, or Trivy.
- **CHAOS-ENGINEERING-PRE-RELEASE**: For critical services, run a limited chaos experiment (LitmusChaos, Toxiproxy) in staging before release; verify graceful degradation under one dependency failure and document the result in the release artifact.

## Suggested Process

1. **Sync Context**: Pull latest code; identify service root, entry points, workers, migrations, configs, deploy manifests; locate local standards.
2. **Index The Service**: Map transport/API layer, business logic layer, data layer, shared clients/libs, workers/crons/outbox/consumers, API contracts/migrations.
3. **Run A Full Review**: Apply `review-code` checklist across service; expand to service-level risk (backward compatibility, dependency health/version drift, rollout safety, operational readiness).
4. **Cross-Service Impact**: Check dependents (client/contract imports, downstream event consumers, shared tables/topics/feature flags, infra objects).
5. **Fix Or Escalate**: Fix release-blocking issues; fix important clear local issues; report follow-ups; escalate product/architecture decisions.
6. **Validate**: Run code generation, build checks, unit/integration tests, linting, manifest validation/dry-run.
7. **Release Readiness**: Verify config in manifests, ports/probes/app IDs align, migrations safe to roll forward, rollback possible, docs/changelog reflect shipped behavior.

## Checklist

- [ ] service boundary and entrypoints identified
- [ ] local standards and docs reviewed when present
- [ ] service layers and key flows mapped
- [ ] code, contracts, data, and dependencies reviewed
- [ ] rollout, config, and operations impact checked
- [ ] clear local fixes applied when in scope
- [ ] repo-local validation completed or explicitly skipped
- [ ] release risks and follow-up items captured

## Common Rationalizations


| Rationalization Thought | Reality |
|---|---|
| "Mark the service release-ready because unit tests pass — SLOs can wait." | Service review audits runtime readiness: SLO error budgets, migrations, dependencies, SBOM, and rollback. |
| "Approve cross-service schema/contract changes without backward-compatibility checks." | Verify forward/backward compatibility, N-1 deploy tolerance, and feature-flag kill switches. |
| "Ignore resilience or failure-injection readiness before high-risk launches." | Confirm chaos/failover posture, secret rotation boundaries, and alert runbooks. |


## Red Flags


- Approving release readiness on unit-test pass without SLO/observability checks
- Forward-incompatible DB migrations or contract changes without rollback plan
- Missing SBOM / vulnerability / secret-exposure posture for production deploy
- Single-point dependencies lacking circuit breakers or graceful degradation


## Failure Modes

- **Review without a fixed point**: a review is requested before the diff is complete. **Mitigation:** fail fast on bad ref or empty diff; surface the failure to the reviewer.
- **Two-axis collapse**: the Standards and Spec axes are merged into a single ranking. **Mitigation:** report the two axes side by side; never pick a single winner across axes.
- **Spec missing silently**: a review proceeds without a spec source. **Mitigation:** if the spec is missing, report "no spec available" and skip the Spec axis; do not invent requirements.
- **Smell baseline over repo standard**: a finding flags a smell that the repo explicitly endorses. **Mitigation:** repo-documented standards override the smell baseline; suppress the smell where the repo endorses it.

## Output Contracts

When the service review produces a structured handoff (release readiness gate, multi-role delivery), emit:

- **`contracts/schemas/incident-report.json`** (or a release-readiness variant) capturing the readiness verdict, the evidence, the blockers, and the residual risk.
- For human-readable reports, the markdown release-readiness summary is the canonical format; emit JSON only when crossing a role boundary.

Skip emission for informal service walkthroughs that do not gate a release.

## Security Guardrails (OWASP ASI)

- **ASI03 Identity & Privilege Abuse**: the service's auth surface and data handling must be reviewed; never expose raw credential patterns in the review findings.
- **ASI04 Supply Chain**: dependency and runtime versions must be schema-validated against the expected manifest; treat unknown versions as untrusted.
- **ASI07 Inter-Agent Communication**: the review deliverable is consumed by SRE, release, and management roles; emit a structured contract so each role can validate.
- **ASI08 Cascading Failures**: a release-blocking issue must be surfaced to the coordinator before the gate opens; do not silently absorb the risk.
- **ASI09 Human-Agent Trust Exploitation**: do not present a service as "release-ready" without the actual evidence; surface the residual risk and the unverified checks.

## Related Skills

- **navigate-service**: Map a service before reviewing it
- **review-code**: Review concrete code paths and diffs
- **security-audit**: Deepen security and trust-boundary review
- **setup-deployment**: Check deployment source-of-truth changes
- **commit-code**: Prepare reviewed fixes for delivery
- Companion reference: [`references/release-readiness-audit-rubric.md`](references/release-readiness-audit-rubric.md)
- Companion example: [`examples/service-release-audit-report.md`](examples/service-release-audit-report.md)