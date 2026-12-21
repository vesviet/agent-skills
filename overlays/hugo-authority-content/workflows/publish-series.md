# Publish Series

End-to-end workflow for producing and publishing a multi-part technical series across the Authority Blog and Learn Hugo sites.

## When to Use

Use this workflow when creating a new series or adding parts to an existing series that must be published on both `authority-blog` (English) and `learn` (Vietnamese) sites.

## Roles

| Step | Owner |
|------|-------|
| Plan series structure | `task-planner` |
| Draft content (Vietnamese) | `content-writer` |
| Translation Orchestration | `agent-coordinator` (teamwork_preview) |
| Translate to English | `content-writer` |
| Code linting review | `reviewer` |
| AI Governance & Conformance | `reviewer` |
| Prepare, commit, and push | `content-writer` or `backend-developer` |
| Go live | `content-manager` or `backend-developer` |

## Steps

### Step 1 — Plan Series Structure

1. Define the series topic, target audience, and number of parts.
2. Create a Table of Contents with part titles and one-line descriptions.
3. Identify prerequisite links and cross-references to existing series.
4. Save the plan under `plan/` with a date-based filename.

### Step 2 — Initialize Series Infrastructure

1. Create the series directory under `learn/content/series/<series-slug>/`.
2. Write `_index.md` with `draft: false`, correct frontmatter (see `content-brand.md`), and TOC linking all parts.
3. Verify URL structure matches Hugo config permalinks.

### Step 3 — Draft Parts (Vietnamese — Learn site)

For each part:
1. Clone frontmatter conventions from sibling series (delimiter, keys, ordering).
2. Include: Prerequisite block, numbered sections, code snippets with docstrings, Production Failure story, CTA/Next Step link.
3. Set `draft: true` until review passes.

### Step 4 — Review and Fix (AI Governance)

Role: `reviewer`
1. **AI Governance Gate**: Ensure all content meets Information Gain standards (firsthand experience, real-world failure stories). Reject any raw AI hallucinations or generic filler.
2. Run code linting checks (Python: `py_compile`/`flake8`, Go: `gofmt`/unused imports).
3. Review frontmatter conformance against `content-brand.md` rules.
4. Fix all blocking issues before proceeding.

### Step 5 — Translate to English (Authority Blog site)

Role: `agent-coordinator` or `teamwork_preview`
1. Create the same directory structure under `authority-blog/content/series/<series-slug>/`.
2. Invoke specialized subagents (`content-writer`) in parallel to translate all parts, maintaining identical code snippets (only translate comments and strings).
3. Update cross-site links to use absolute URLs where needed.

### Step 6 — Final Translation Review

Role: `reviewer`
1. Run `reviewer` role on the English translation for consistency with existing Authority Blog series.
2. Verify no unused imports, no placeholder content, no broken internal links, and strict adherence to English terminology.

### Step 7 — Prepare and Stage Commit

Role: `backend-developer` or `content-writer` (via `commit-code`)

1. Review changes across both repos:
   - Learn repo: inspect `git status` and `git diff`
   - Authority Blog repo: inspect `git status` and `git diff`
2. Run pre-commit checks (Hugo build test, code snippet linting, frontmatter schema validation).
3. **Explicit User Approval Gate (Commit)**:
   - Present the staged diff and proposed commit messages to the user:
     - Learn: `feat(content): add <series-name> series`
     - Authority Blog: `feat(content): add <series-name> series (EN translation)`
   - Do NOT run `git commit` without explicit in-session user confirmation.
4. **Explicit User Approval Gate (Push)**:
   - Once committed, request separate explicit user confirmation before executing `git push`.
   - Never push automatically; treat push as an independent user-gated action per `core/rules/code.md`.
5. Verify both repos show clean `git status`.

### Step 8 — Go Live

Role: authorized publisher/user for production release; Content Manager retains editorial approval only.

1. Only after separate user confirmation for the production release tied to the target and reviewed artifact, an authorized publisher updates `draft: false` as part of the approved release process. The prior approval to commit or push is not production-release confirmation.
2. Run `hugo --gc --minify` on both sites and record actual build/link validation results.
3. Execute the release under repository policy and record target, artifact revision, publisher identity, timestamp, result and evidence in the lifecycle handoff.
4. Verify live pages only after publisher execution is recorded; do not infer publication from a draft-flag change alone.

## Checklist

- [ ] Series plan reviewed and approved
- [ ] `_index.md` created with TOC and `draft: false`
- [ ] All parts drafted with required structure (prerequisite, failure story, CTA)
- [ ] Code snippets pass linting (no unused imports, valid syntax)
- [ ] Content Manager editorial decision recorded separately from technical/domain reviews
- [ ] applicable code, source, consent and review checks completed for the content
- [ ] User confirmation for the exact production target/revision recorded separately from commit/push approvals
- [ ] Authorized publisher execution and result recorded before setting published status

### Failure Modes

- **Plan saved without Table of Contents**: a series plan is filed without a numbered part list. **Mitigation:** Step 1 requires a TOC with part titles and one-line descriptions; reject the plan when the TOC is missing.
- **Frontmatter drift across series parts**: a part uses a different frontmatter shape than the sibling parts. **Mitigation:** Step 3 requires cloning the frontmatter from the nearest sibling; reject the part when the shape drifts.
- **AI Governance gate bypassed**: a draft ships without the firsthand experience, real-world failure stories, or Information Gain. **Mitigation:** Step 4 enforces the AI Governance Gate; reject the draft when the gate fails.
- **Code snippet fails linting**: a Python or Go snippet in the draft has unused imports or syntax errors. **Mitigation:** Step 4 requires `py_compile` / `flake8` / `gofmt` to pass; reject the draft when the lint fails.
- **Translation parallelization loses semantic consistency**: parallel subagent translations drift in terminology or formatting. **Mitigation:** Step 6 enforces a reviewer pass for terminology consistency; reject the English translation when the drift is unresolved.
- **Draft flag toggled before review**: a part is set to `draft: false` before the AI Governance gate and the reviewer pass complete. **Mitigation:** Step 8 requires the draft flag to be toggled only after both gates pass; reject the change when the order is reversed.
- **Cross-site link drift**: a Vietnamese URL on Learn does not have the matching English URL on Authority Blog. **Mitigation:** Step 5 requires absolute URLs for cross-site links; reject the build when the links are relative.
- **Unconfirmed commit or push executed**: an agent runs `git commit` or `git push` without explicit user confirmation. **Mitigation:** Steps 7 and 8 enforce explicit user approval gates per `core/rules/code.md` (META-RULE); halt execution and await approval before modifying git history or pushing remotes.
- **Push assumed from commit confirmation**: an agent pushes changes immediately following commit approval. **Mitigation:** treat commit and push as two distinct, independently gated user approvals.

### Output Contracts

When this workflow produces a structured handoff, emit:

- **`contracts/schemas/content-handoff.json`** (or markdown frontmatter block) from each draft, capturing the part slug, the language, the frontmatter gate verdict, the AI Governance verdict, and the reviewer verdict.
- **`contracts/schemas/coordination-plan.json`** from Step 5, capturing the parallel subagent dispatch and the translation order.
- **`contracts/schemas/document-manifest.json`** (or frontmatter block) from Step 7-8, capturing the published series, the languages, and the go-live commit hashes.