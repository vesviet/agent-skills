# GitHub Actions SHA Pinning, OIDC & SLSA Provenance Specifications

Normative reference for `configure-ci-cd-pipeline`.

## 1. Supply-Chain Pinning Rules (OWASP ASI04)

- Pin every remote action with its full 40-character hexadecimal git commit SHA:
  `uses: actions/checkout@b4ffde65f46336ab88eb53be808477a3936bae11 # v4.1.1`
- Ban mutable major/minor tags (`@v4`, `@v4.2`) and branch names (`@main`, `@master`).
- Pin container runner images by `@sha256:...` digest where supported.

## 2. Script Injection & `pull_request_target` Ban

- Never interpolate untrusted GitHub context directly inside `run:`:
  - Bad: `echo "${{ github.event.issue.title }}"`
  - Good: bind to `env: ISSUE_TITLE: ${{ github.event.issue.title }}` and quote `"$ISSUE_TITLE"`.
- Never execute `actions/checkout` with `ref: ${{ github.event.pull_request.head.sha }}` under `pull_request_target`.

## 3. Permissions & OIDC Baseline

- Set workflow root `permissions: { contents: read }`.
- Grant `id-token: write` solely to dedicated publish/deploy jobs gated by GitHub Environment protection rules.
