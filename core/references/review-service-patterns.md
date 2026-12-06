# Review Service - Extended Patterns & Procedures

> Companion reference for `core/skills/repo-ops/review-service/SKILL.md`

## Review Artifact

Create or update a repo-local review artifact when the repository has a convention for it. Good examples:
- `docs/reviews/<service>-review.md`
- `docs/checklists/<service>-release.md`
- a service-local release note or changelog entry

Do not force a specific docs layout if the repo uses a different convention.

## Output Format Reference

```markdown
## Service Review: <service>

Status: Ready | Needs Work | Not Ready

### Blocking
1. [file:line] Blocking issue

### Important
1. [file:line] Issue that should be fixed before release

### Follow-Up
1. [file:line] Follow-up issue

### Completed Fixes
1. Short description

### Validation
- build: pass/fail
- tests: pass/fail/not run
- lint: pass/fail/not run
- deploy checks: pass/fail/not run

### Release Risks
- short list of remaining risk or unknowns
```

## Extended Suggested Process

### 1. Sync Context
- Pull the latest code when allowed
- Identify the service root, entry points, worker processes, migrations, configs, and deploy manifests
- Locate local standards under `docs/standards/`, `docs/infrastructure/`, or equivalent

### 2. Index The Service
Map the service before judging it:
- transport or API layer
- business logic layer
- data layer
- shared clients and shared libraries
- worker, cron, outbox, or event consumers
- API contracts and migrations

### 3. Run A Full Review
Apply the `review-code` checklist across the service, then expand to service-level risk:
- backward compatibility for APIs and events
- dependency health and version drift
- rollout safety for schema and config changes
- operational readiness such as probes, limits, alerts, and recovery path

### 4. Cross-Service Impact
Check who depends on this service:
- imports of its client or contract packages
- downstream event consumers
- shared tables, topics, or feature flags
- infra objects tied to the service name or ports

### 5. Fix Or Escalate
- fix release-blocking issues before considering release
- fix important issues when the solution is clear and local
- report lower-risk follow-up items unless they are trivial to address
- stop and escalate when a fix requires product or architecture decisions

### 6. Validate
Run the validations that make sense for the repo:
- code generation
- build checks
- unit or integration tests
- linting
- manifest validation or dry-run checks

### 7. Release Readiness
Verify that:
- config added in code exists in manifests or runtime config
- ports, probes, and app IDs line up
- migrations are safe to roll forward
- rollback is possible
- docs and changelog reflect the shipped behavior

## Adaptation Notes

Adapt these assumptions to the active repo:
- `common/` may be a different shared module
- `gitops/` may instead be `deploy/` or `k8s/`
- standards docs may live outside `docs/standards/`
- some services may not have workers, events, protobuf, or separate manifests

Skip absent concepts. Do not mark them as findings just because this pack mentions them.

## Related

- `core/skills/backend/navigate-service/SKILL.md` — Map a service before reviewing it
- `core/skills/repo-ops/review-code/SKILL.md` — Review concrete code paths and diffs
- `core/skills/security-data/security-audit/SKILL.md` — Deepen security and trust-boundary review
- `core/skills/platform/setup-deployment/SKILL.md` — Check deployment source-of-truth changes
- `core/skills/repo-ops/commit-code/SKILL.md` — Prepare reviewed fixes for delivery
- Companion reference: [`references/release-readiness-audit-rubric.md`](references/release-readiness-audit-rubric.md)
- Companion example: [`examples/service-release-audit-report.md`](examples/service-release-audit-report.md)