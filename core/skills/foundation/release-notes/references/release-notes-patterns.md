# Release Notes - Extended Patterns & Procedures

> Companion reference for `core/skills/foundation/release-notes/SKILL.md`

## Output Format Reference

```markdown
# Release Notes — <Service or Product> v<version> (<date>)

## ⚠️ Breaking Changes

- **[API]** <What changed and what breaks>. Upgrade path: <what consumers must do>.
- **[Operator]** <Config or infra change required>. See [migration guide](<link>).

## ✨ New Features

- **[User]** <What users can now do>.
- **[API]** <New endpoint or capability>.

## 🛠️ Improvements

- <What improved and why it matters to users>.

## 🐛 Defect Fixes

- <What was broken and what correct behavior looks like now>.

## 🔒 Security

- <Minimal description of the vulnerability class fixed>. Update recommended.

## ⚠️ Deprecations

- **<Feature or endpoint>** is deprecated and will be removed in <version or date>. Use <alternative> instead.

## 📋 Operator Notes

- <Config change, migration step, or infra action required>.

## 📦 Upgrade Notes

<Consolidated upgrade path when multiple changes require coordinated action.>
```

## Extended Suggested Process

### 1. Collect The Changes

Gather:
- Merged pull requests or commits since the last release
- Closed tickets or issues that changed user-facing behavior
- Schema or API contract changes
- Dependency upgrades with behavioral impact
- Configuration changes that operators must act on

Discard internal refactors, test-only changes, and dependency bumps with no behavioral impact unless they affect upgradeability.

### 2. Classify By Type And Audience

Sort changes into:

| Type | When to use |
|------|-------------|
| **Breaking Change** | Removes or incompatibly changes an existing behavior, API, or contract |
| **New Feature** | Adds net-new capability users can opt into |
| **Improvement** | Enhances existing behavior without removing anything |
| **Bug Fix** | Corrects unintended behavior |
| **Deprecation** | Marks something for future removal with a timeline |
| **Security** | Addresses a vulnerability — use minimal exploit detail |
| **Upgrade / Operator Note** | Requires action from operators, admins, or platform teams |

Label each by audience when needed:
- `[User]` — visible to end users
- `[API]` — affects API consumers or integrators
- `[Operator]` — requires infrastructure or config action
- `[Internal]` — relevant to developers integrating the service

### 3. Draft Notes For Each Change

For each entry:
- **What changed** — one clear sentence from the user's perspective
- **Why it matters** — optional; include when the benefit is not obvious
- **Action required** — required for breaking changes and deprecations

Breaking changes must include:
- what breaks
- what the migration path is
- a deadline or timeline if the old behavior will be fully removed

### 4. Review Gate

Before publishing, verify:
- breaking changes are listed first and clearly labeled
- every breaking change has an upgrade path
- security fixes do not expose exploit details
- language is audience-appropriate (no internal process references)
- notes are accurate and do not over-claim completeness of a partial fix
- links to migration guides, changelogs, or docs are valid

## Related

- `core/skills/documentation/write-documentation/SKILL.md` — Write or update longer-form migration guides, API references, or runbooks
- `core/skills/repo-ops/commit-code/SKILL.md` — Prepare the release commit and tag
- `core/skills/repo-ops/review-service/SKILL.md` — Confirm release readiness before communication goes out
- `core/skills/documentation/write-tech-radar/SKILL.md` — Document longer-term technology direction changes
- Companion reference: `references/keep-a-changelog-and-semver-governance.md`
- Companion example: `examples/enterprise-platform-release-notes.md`