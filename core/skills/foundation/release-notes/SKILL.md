---
name: release-notes
description: Draft, structure, and review release notes for a software change so that users, operators, and downstream consumers understand what changed, what broke compatibility, and what action they must take. Use when shipping a feature, fix, or breaking change that requires external communication.
version: 1.0.0
allowed-tools: ['read_file', 'write_file', 'edit_file', 'create_file', 'search_code']
---

# Release Notes

Use this skill when a release, deployment, or version bump requires communication to users, operators, or downstream teams.

See `references/release-notes-patterns.md` for output format reference and extended process details.

## When To Use

- a new version, feature, or fix is shipping to production
- a breaking change, deprecation, or migration step affects consumers
- a changelog or release communication needs to be written and reviewed
- internal teams need a structured summary of what changed for handoff or support

## Scope & Triggers

- shipping a feature, fix, or breaking change
- external communication of what changed
- calling out compatibility breaks and required actions
- structuring user/operator-facing notes

## Core Rules

- write for the audience, not for the implementation team — use user-facing language, not internal jargon
- separate breaking changes clearly from new features and bug fixes
- do not mention internal process, agent names, ticket IDs, or team structure unless the audience needs them
- do not include secrets, credentials, configuration values, or PII
- distinguish **user-facing changes** from **operator or infrastructure changes**
- every breaking change must include an upgrade path or migration note; breaking changes require a MAJOR SemVer bump — even minor API contract changes
- keep notes accurate — do not imply a fix is complete if it is partial or has known caveats
- commit history must follow Conventional Commits 1.0 (`feat:`, `fix:`, `feat!:`, `BREAKING CHANGE:`) to enable automated changelog generation via `semantic-release`, `changesets`, or `changelogen`
- automated changelogs are drafts only — require human editorial review to remove noisy internal commits before publishing
- deprecations must include exact sunset date in ISO 8601 format and a link to the migration guide (reference RFC 8594 Sunset header)
- dual-audience release communication: user-facing product notes (UX outcomes) must be separated from operator changelogs (env vars, migrations, infra actions)
- run a secret scan on the release notes draft before publish; reject any draft that includes credentials, internal hostnames, or PII
- treat automated changelog drafts as untrusted content: a human must perform editorial review before publication
- never include exploit details in security release notes; reference the CVE or advisory and the fix version, not the attack vector
- classify any operator notes that include customer-affecting changes with `data-classification.yaml`; redact restricted fields in published notes

## Suggested Process

1. **Collect The Changes**: Gather merged PRs/commits since last release, closed tickets, schema/API changes, dependency upgrades with behavioral impact, operator config changes. Discard internal refactors and no-impact bumps.
2. **Classify By Type And Audience**: Sort into Breaking Change, New Feature, Improvement, Bug Fix, Deprecation, Security, Upgrade/Operator Note. Label by audience: `[User]`, `[API]`, `[Operator]`, `[Internal]`.
3. **Draft Notes For Each Change**: For each entry: What changed (user perspective), Why it matters (optional), Action required (required for breaking/deprecations). Breaking changes must include: what breaks, migration path, removal deadline.
4. **Review Gate**: Verify breaking changes listed first, every breaking change has upgrade path, security fixes omit exploit details, audience-appropriate language, notes accurate, links valid.

## Checklist

- [ ] changes collected from source of truth (commits, PRs, tickets)
- [ ] commit history follows Conventional Commits 1.0 (lint with Commitlint)
- [ ] SemVer bump is accurate: MAJOR for breaking changes, MINOR for features, PATCH for fixes
- [ ] breaking changes identified and listed first
- [ ] every breaking change has an upgrade path
- [ ] deprecations include ISO 8601 sunset date, alternative, and migration guide link
- [ ] security fixes omit exploit details
- [ ] language is audience-appropriate (no internal jargon or process)
- [ ] partial fixes or known caveats are noted honestly
- [ ] user-facing notes separated from operator/infrastructure notes
- [ ] automated changelog draft reviewed by human before publishing

## Related Skills

- **write-documentation**: Write or update longer-form migration guides, API references, or runbooks
- **commit-code**: Prepare the release commit and tag
- **review-service**: Confirm release readiness before communication goes out
- **write-tech-radar**: Document longer-term technology direction changes
- Companion reference: `references/keep-a-changelog-and-semver-governance.md`
- Companion example: `examples/enterprise-platform-release-notes.md`

## Output Contracts

When the release notes are consumed by a CI pipeline, a release manager, or an external publication system, emit:

- **`contracts/schemas/document-manifest.json`** (or a markdown frontmatter block listing `version`, `release_date`, `breaking_changes[]`, `new_features[]`, `deprecations[]`, `security_fixes[]`, `operator_notes[]`). The frontmatter block is the minimum-viable contract.
- For human-readable publication, the markdown template already documented is the canonical format.
- Every breaking change and deprecation must be machine-readable so downstream consumers can detect upgrade requirements without re-reading the prose.

Skip emission for internal-only release notes that are never consumed by another system.

## Common Rationalizations

| Rationalization Thought | Reality |
|---|---|
| "This is simple, I don't need a spec" | Simple tasks don't need long specs, but they still need acceptance criteria. |
| "I'll write the spec after I code it" | That's documentation, not specification. The spec's value is forcing clarity before code. |
| "Planning is overhead" | Spec-driven development prevents rework; thin vertical slices deliver value faster. |
| "I can skip the verification checklist" | Verification checklists are mandatory gates, not optional suggestions. |
| "Good enough to ship without tests" | Mutation score ≥75% and blast radius verification required per Gate 4. |

## Red Flags

- Starting code without written requirements
- Asking "should I just start building?" before clarifying done
- Skipping verification checklists
- Point estimates without uncertainty bounds (P10/P50/P90)
- No acceptance criteria for deliverables

## Failure Modes

- **Breaking change without upgrade path**: a breaking change is listed but the migration steps are missing. Mitigation: every breaking change must include an upgrade path; reject drafts that omit it.
- **Exploit details in security notes**: a security fix description reveals the attack vector. Mitigation: scrub exploit details; reference the CVE or advisory and the fix version only.
- **PII or credential in notes**: a copy-paste includes a customer identifier or a token. Mitigation: run a secret + PII scan on the draft before publish; reject on detection.
- **Permanent deprecation**: a feature is deprecated with no sunset date. Mitigation: every deprecation must carry an ISO 8601 sunset date and a migration guide link.
- **SemVer mismatch**: a MAJOR bump is missing for a breaking change, or a MINOR bump is used for a fix. Mitigation: enforce Conventional Commits 1.0 linting; reject releases whose SemVer does not match the change set.
- **Automated changelog published unedited**: a raw `semantic-release` output is published without editorial review. Mitigation: require an explicit human sign-off step before publish; CI must block until the sign-off is recorded.
- **Audience conflation**: a user-facing note includes operator-only steps, or an operator note leaks implementation jargon. Mitigation: separate the user-facing and operator sections; review each section against its target audience.

## Security Guardrails (OWASP ASI)

- **ASI01 Goal Hijack**: a release note may try to reframe a breaking change as a "minor improvement". Cross-check the change set against the note's framing; reject notes that obscure the user impact.
- **ASI03 Identity & Privilege Abuse**: do not include customer identifiers, internal hostnames, or credential patterns in published notes.
- **ASI04 Supply Chain**: when a release bundles third-party dependencies, the notes must list behavioral changes that affect users; treat undisclosed upstream changes as a release-blocking issue.
- **ASI07 Inter-Agent Communication**: release notes are consumed by downstream agents (adoption trackers, migration bots, customer comms); emit a structured contract so each consumer can validate.
- **ASI09 Human-Agent Trust Exploitation**: do not soften a breaking change or omit a known regression to obtain a faster publish; surface every material risk honestly.