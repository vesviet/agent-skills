---
name: configure-ci-cd-pipeline
description: Design and harden CI/CD pipelines with SHA-pinned GitHub Actions, least-privilege OIDC permissions, build-matrix caching, SBOM artifact attestation, and fail-closed security gates. Use when creating or auditing GitHub Actions workflows, test matrices, release pipelines, or supply-chain CI controls.
version: 1.0.0
allowed-tools: ['read_file', 'write_file', 'edit_file', 'create_file', 'search_code', 'run_tests', 'run_linter', 'run_build', 'execute_command']
---

# Configure CI CD Pipeline

Use this skill when building, optimizing, or hardening automated CI/CD workflows (GitHub Actions or equivalent runners) for fast feedback and OWASP ASI04 supply-chain integrity.

## When to Use

- authoring or refactoring GitHub Actions workflows, test matrices, and cache keys
- hardening workflow security (`permissions`, SHA pinning, OIDC token federation, SBOM attestation)
- eliminating flaky CI retries, slow uncached dependency installs, or `pull_request_target` injection traps
- enforcing merge-blocking lint, typecheck, secret scanning, and test coverage gates

## Core Rules

- **Immutable Commit-SHA Action Pinning (OWASP ASI04)**: Pin EVERY third-party `uses:` step in CI workflows to a full 40-character commit SHA (`uses: actions/checkout@<40-hex-sha> # v4.x`), never mutable tags (`@v4`, `@main`).
- **Least-Privilege `permissions:` Block**: Declare top-level `permissions: { contents: read }` and elevate job-level scopes (`id-token: write`, `attestations: write`) only on jobs that require OIDC or artifact provenance.
- **Prevent `pull_request_target` Pwn-Request RCE**: Never check out untrusted PR head code inside a `pull_request_target` or privileged `workflow_run` job with write tokens or repository secrets.
- **OIDC Over Long-Lived Static Secrets**: Authenticate cloud/registry deploys via short-lived OIDC (`aws-actions/configure-aws-credentials`, npm Trusted Publishing) instead of standing API keys.
- **Fail-Closed Deterministic Gates**: Run secret scanning (`gitleaks`), lockfile-strict installs (`npm ci` / `uv sync --frozen`), unit/integration tests, and `audit_workflow_pinning.py` cleanly before promotion; cancel stale PR runs with `concurrency`.

## Suggested Process

### 1. Audit Trigger & Trust Boundary
Map triggers (`pull_request`, `push`, `workflow_dispatch`), separate untrusted fork PR checks from privileged deploy/release jobs, and declare top-level `permissions: read-all` or `contents: read`.

### 2. Design Fast Matrix & Deterministic Caching
Key caches strictly on OS + lockfile hash (`package-lock.json`, `uv.lock`, `go.sum`), enable fail-fast cancellation (`concurrency.cancel-in-progress`), and verify zero writable shared caches on fork PRs.

### 3. Pin Actions, Wire OIDC & Emit Provenance
Resolve full 40-char commit SHAs for every action, add dependency/secret scanning + SBOM generation (`CycloneDX`/`SPDX`), and attach SLSA build provenance attestation on release artifacts.

### 4. Lint & Dry-Run Verify
Run `audit_workflow_pinning.py` against all `.github/workflows/*.yml` files cleanly and verify CI pass on a clean PR branch.

## Checklist

- [ ] every third-party `uses:` reference pinned to a 40-char immutable commit SHA
- [ ] explicit minimal `permissions:` declared at workflow/job scope (zero default write-all)
- [ ] zero unsafe `pull_request_target` + PR head checkout combinations
- [ ] lockfile-enforced dependency installation and OS + lockfile hash caching active
- [ ] secret scanning, SAST/lint, and `audit_workflow_pinning.py` enforced fail-closed

## Red Flags

| Rationalization Thought | Reality & Risk | Positive Corrective Action |
| :--- | :--- | :--- |
| "Pinning `@v4` is official and easier to read than a 40-char SHA." | Compromised upstream tags silently inject malware into every CI run and secret. | Pin full 40-char commit SHA with a human version comment (`# v4.x`). |
| "Default `GITHUB_TOKEN` permissions save YAML lines." | Grants write access across code, packages, and checks on compromised steps. | Declare explicit `permissions: contents: read` at top level. |
| "Use `pull_request_target` so fork PRs can run deploy previews with secrets." | Untrusted PR code executes inside privileged runner and exfiltrates secrets. | Keep fork builds unprivileged under `pull_request` with zero write tokens. |
| "Ignore failing cache or secret-scan steps with `continue-on-error: true`." | Leaks credentials or broken builds directly to `main`. | Make security, pinning, and test gates fail-closed (`continue-on-error: false`). |

## Output Contracts

When pipeline changes cross DevOps/Release or Security boundaries, emit:

- **`contracts/schemas/deployment-plan.json`** capturing workflow paths, OIDC roles, SBOM/attestation steps, and gate verification results.

## Common Rationalizations

| Rationalization | Reality |
|---|---|
| "Deploy first, monitor later" | Liveness/readiness probes, resource limits, and rollback plans required pre-deploy. |
| "Observability is optional" | Structured logging, RED/USE metrics, and distributed tracing mandatory. |
| "CI/CD can be manual" | Automated pipeline with sandbox tiers (Tier 1-3) per execution-sandbox.md. |
| "Secrets in config maps are fine" | ExternalSecrets/ESO required; no plaintext secrets in GitOps. |
| "Rollback plan can be improvised" | Feature flag kill-switch and ISO 8601 cleanup target per slice. |

## Failure Modes

- **Tag-hijack supply chain compromise**: mutable `@v3` tag force-pushed to malicious commit steals secrets. Mitigation: enforce 40-char SHA pinning (`audit_workflow_pinning.py`).
- **Script injection via `${{ github.event.pull_request.title }}`**: untrusted PR title/branch name interpolated into `run:` shell executes arbitrary commands. Mitigation: pass event strings through `env:` variables and quote properly.
- **Cross-PR cache poisoning**: fork PR writes malicious artifacts into shared default cache key. Mitigation: scope caches by branch and exclude untrusted triggers from write-privileged jobs.

## Security Guardrails (OWASP ASI)

- **ASI03 Identity & Privilege Abuse**: use ephemeral OIDC federation instead of standing deploy secrets.
- **ASI04 Supply Chain**: enforce SHA-pinned actions and SLSA provenance attestations on release binaries/packages.
- **ASI05 RCE Guard**: forbid direct `${{ github.event.* }}` expression interpolation inside `run:` shell blocks.

## Related Skills

- **setup-deployment**: Coordinate application rollout steps triggered after CI gates pass
- **supply-chain-security**: Enforce SBOM, Cosign signing, and CycloneDX compliance
- **manage-secrets**: Rotate OIDC trust policies and scoped environment secrets
- **write-tests**: Ensure test suites run hermetically inside CI matrix runners
- Companion reference: [`references/github-actions-sha-pinning-and-slsa-specs.md`](references/github-actions-sha-pinning-and-slsa-specs.md)
- Companion example: [`examples/hardened-ci-matrix-workflow.yml`](examples/hardened-ci-matrix-workflow.yml)