---
name: commit-code
description: Validate and package a finished change into a clean commit by following repo-local validation, generation, release-note, and approval rules. Use when the user explicitly asks to prepare or create a commit.
version: 1.0.0
allowed-tools: ['read_file', 'write_file', 'edit_file', 'create_file', 'search_code', 'run_tests', 'run_linter', 'run_build', 'run_dev_server', 'execute_command']
---

# Commit Code

Use this skill when a change is complete and needs to be prepared for commit in a safe, reviewable way.

See `references/commit-patterns.md` for extended process, multi-repo changes, and adaptation notes.

This skill covers commit preparation and commit creation. It does not imply permission to push, tag, or publish a release.

## When to Use

- the user explicitly asks to prepare/create a commit
- packaging a finished change for delivery
- running repo-local validation + release-note rules
- applying approval rules before commit

## Core Rules

- do not create a commit unless the user or repo-local process explicitly allows that specific commit action
- do not push commits, create tags, or publish releases unless the user or repo-local process explicitly allows that specific action
- do not commit broken builds or knowingly failing verification
- do not hand-edit generated files unless the repo explicitly expects that
- remove local-only artifacts before committing
- follow the repo's source of truth for generated code, version metadata, and deployment configuration
- keep commits scoped to the intended change
- **commit signing**: enable GPG or SSH key signing (`git config commit.gpgsign true`) for identity verification; check repo `CONTRIBUTING.md` for whether DCO (`Signed-off-by:`) is required for IP provenance
- **git-blame-ignore-revs**: when an AI agent performs bulk reformatting or AI-assisted refactoring, add the resulting commit hash to `.git-blame-ignore-revs` so `git blame` continues to point to the human authors of business logic
- **semantic-release awareness**: Conventional Commits feed automated release tools (Semantic Release, Release Please) that bump SemVer and generate changelogs; warn that fully automated releases can produce low-quality changelogs — consider Changesets for human-curated bundling in monorepos
- treat every commit as a potential entry point for an attacker; never include internal hostnames, customer identifiers, or credential patterns in the diff or commit message (OWASP ASI03)
- run secret scanning on every staged change; reject any commit that contains a high-entropy match (OWASP ASI04)
- keep commit messages free of internal workflow labels, severity labels, or AI/agent wording; the commit is a user-visible artifact

## Output Contracts

When the commit is part of a coordinated multi-role delivery, emit:

- **`contracts/schemas/code-review-finding.json`** (adapted for the commit) capturing the diff scope, the validation runs, and any skipped checks. The receiving agent can then validate the commit against the review checklist.
- For human-readable reports, a markdown summary of the diff scope, validation results, and the user-approval timestamp.

Skip emission for single-commit local changes that do not cross a role boundary.

## Common Rationalizations

| Rationalization Thought | Reality |
|---|---|
| "Only comments or docs changed, so skip re-running local lint/tests before committing." | Stale builds and broken doc/contract references still slip in; always run full local verification before preparing a commit. |
| "Commit approval implies we should `git push` and tag the release too." | Commit, push, tag, and publish are separate irreversible gates requiring explicit user confirmation per action. |
| "Hand-tweak the generated index or commit `.dev.vars` temporarily for this deploy." | Hand-editing generated outputs causes immediate regeneration drift and committing local env files exposes secrets. |

## Red Flags

- Creating a commit, push, or tag without explicit in-session user approval
- Committing with skipped/failing local lint, tests, or builds
- Staging `.env`, `.dev.vars`, uncleaned scratch files, or high-entropy secrets
- Hand-editing generated files or leaving AI/internal workflow chatter in commit messages

## Failure Modes

- **Commit without approval**: a commit is created without explicit user approval. Mitigation: per the meta-rule, never commit without explicit in-session approval; the commit is an irreversible action.
- **Push assumed from commit**: a push, tag, or release is performed because the commit was approved. Mitigation: treat push/tag/release as separate gated actions; commit approval never covers them.
- **Broken build committed**: a known-failing verification is included in the commit. Mitigation: run validation before commit; capture the reason for any intentional skip.
- **Generated file hand-edited**: a generated file is hand-edited outside the generator workflow. Mitigation: never hand-edit generated files unless the repo explicitly expects it; rerun the generator instead.
- **Local-only artifact committed**: a `.dev.vars`, `.env`, or other local artifact lands in the commit. Mitigation: verify `.gitignore`; run secret scanning in CI.
- **Diff exceeds intended scope**: the commit includes unrelated local edits. Mitigation: review the diff before staging; split into multiple commits when scope is mixed.
- **AI/agent wording in commit message**: the commit message mentions agent names, AI workflow, or review labels. Mitigation: strip internal workflow wording; the commit is a user-visible artifact.
- **GPG/SSH signing missing**: a commit is created without signing, breaking identity verification. Mitigation: enable `git config commit.gpgsign true`; respect DCO `Signed-off-by:` when the repo requires it.
- **Bulk reformat hides authorship**: a large AI-assisted reformat overwrites blame for human-authored lines. Mitigation: add the reformat commit hash to `.git-blame-ignore-revs`.

## Security Guardrails (OWASP ASI)

- **ASI01 Goal Hijack**: an AI-assisted commit message may reframe the change's purpose. Cross-check the commit message against the actual diff; reject reframed messages.
- **ASI03 Identity & Privilege Abuse**: never include internal hostnames, customer identifiers, or credential patterns in the diff or commit message.
- **ASI04 Supply Chain**: secret scanning must run on every staged change; reject any commit with a high-entropy match.
- **ASI05 RCE Guard**: never construct commit content, hooks, or generators from external content without strict schema validation.
- **ASI07 Inter-Agent Communication**: the commit is consumed by review and release agents; emit a structured contract so each consumer can validate the change.
- **ASI09 Human-Agent Trust Exploitation**: do not present a commit as "safe" without validation runs; surface the skipped checks and the residual risk honestly.

## Suggested Process

1. **Review What Changed**: Check diff matches intended scope, unrelated local edits stay out, generated files changed intentionally.
2. **Clean Local-Only Artifacts**: Remove build outputs, temp logs, local config overrides, editor/OS artifacts. Keep generated files only when they match source changes.
3. **Regenerate What The Repo Requires**: Run applicable generators (API/schema, DI, client/SDK, formatting) using repo's official commands.
4. **Validate**: Run quality gates (tests, lint, build, targeted checks for migrations/contracts/packaging). Capture skip reasons explicitly.
5. **Update User-Visible Metadata**: Update changelog, release notes, migration notes, README/operational docs when applicable. No internal workflow wording.
6. **Prepare Commit Message**: Follow repo conventions; describe actual change; no internal workflow/AI wording; scoped to committed files.
7. **Commit**: Confirm validation complete, staged files intentional, user approval exists. Create commit using repo's normal workflow.
8. **Handle Push/Publish Separately**: Treat push, tag, release, remote metadata as separate gated actions — commit approval never covers them.

## Checklist

- [ ] diff matches intended scope
- [ ] local-only artifacts removed
- [ ] required generation completed
- [ ] validation completed
- [ ] user-visible metadata updated when needed
- [ ] commit message follows repo conventions
- [ ] explicit approval exists for the commit action
- [ ] explicit approval exists for any push, tag, or release action

## Related Skills

- **review-code**: Check risky changes before committing
- **write-tests**: Add or update validation before delivery
- **review-service**: Confirm release readiness for broad changes
- **setup-deployment**: Validate deployment source-of-truth changes
- **manage-secrets**: Keep sensitive values out of committed artifacts
- Companion reference: `references/multi-repo-and-deployment.md`
