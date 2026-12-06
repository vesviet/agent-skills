# Commit Code - Extended Patterns & Procedures

> Companion reference for `core/skills/repo-ops/commit-code/SKILL.md`

## Extended Suggested Process

### 1. Review What Changed

Check:
- which files changed
- whether the diff matches the intended scope
- whether unrelated local edits should stay out of the commit
- whether generated files changed intentionally

### 2. Clean Local-Only Artifacts

Remove or unstage files that should not ship, such as:
- build outputs
- temporary logs
- local config overrides
- editor or OS artifacts

If the repo expects certain generated files to be committed, keep them only when they match the source changes.

### 3. Regenerate What The Repo Requires

Run only the generators that apply to this change, for example:
- API or schema generation
- dependency injection generation
- client or SDK generation
- code formatting or scaffolding steps

Use the repo's official commands instead of guessing.

### 4. Validate

Run the normal quality gates for the repo, such as:
- tests
- lint or static analysis
- build
- targeted checks for migrations, contracts, or packaging

If you intentionally skip a check, capture the reason explicitly.

### 5. Update User-Visible Metadata

Update what the repo expects, when applicable:
- changelog
- release notes
- migration notes
- README or operational docs

Do not include internal workflow wording in commit text or other user-visible artifacts.

### 6. Prepare The Commit Message

The commit message should:
- follow repo-local conventions first
- describe the actual change, not the process around it
- stay free of internal workflow labels or AI/agent wording
- stay scoped to the files being committed

If the repo uses structured commit formats, follow that format. Otherwise prefer a short, descriptive subject.

Examples:
- `add order history endpoint`
- `fix duplicate payment callback handling`
- `split pricing validation into separate module`

### 7. Commit

Before committing, confirm:
- validation is complete
- staged files are intentional
- user approval exists for the commit action

Then create the commit using the repo's normal workflow.

### 8. Handle Push Or Publish Separately

After the commit exists, treat these as separate gated actions:
- pushing a branch or commit
- creating a tag
- opening or publishing a release
- updating remote release metadata

Do not assume commit approval also covers any of these actions.

## Multi-Repo Or Shared Module Changes

Multi-repo or shared-module changes and deployment or release config changes are documented in [`references/multi-repo-and-deployment.md`](references/multi-repo-and-deployment.md).

## Adaptation Notes

- not every repo uses structured commit types
- not every repo commits generated files
- validation may be full-repo or target-specific depending on the codebase
- release notes, version files, or deployment manifests may live in another repo

## Related Skills

- **review-code**: Check risky changes before committing
- **write-tests**: Add or update validation before delivery
- **review-service**: Confirm release readiness for broad changes
- **setup-deployment**: Validate deployment source-of-truth changes
- **manage-secrets**: Keep sensitive values out of committed artifacts