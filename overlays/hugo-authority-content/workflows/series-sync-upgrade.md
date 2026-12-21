---
name: series-sync-upgrade
description: Evidence-based synchronized upgrade of related Hugo series content across authority-blog and learn, with applicable review and separate authorized release.
version: 1.0.0
roles:
  - researcher
  - content-writer
  - content-manager
  - seo-analyst
  - technical-writer
  - reviewer
---

# Series Sync Upgrade Workflow (`learn` + `authority-blog`)

Review and refresh a Hugo series across `learn` and `authority-blog` when existing content, audience needs or a scoped improvement brief justify the work. Research depth, technical checks and SEO validation depend on the claims, artifacts and site policy. Editorial/technical review does not authorize production release.

## Preconditions

- Identify target chapters, audience goals, current source material and site-specific requirements.
- Record baseline indexes when the series workflow requires them; do not fabricate metrics.
- Confirm authorized access and separate commit, push and production-release approvals under repo policy.

## Role Pipeline (per chapter as applicable)

| Phase | Owner | Output |
| :--- | :--- | :--- |
| Research (when warranted) | `researcher` | Source/evidence references and limitations |
| Index refresh | `content-manager` | Accurate lifecycle and scope tracking |
| Chapter drafting | `content-writer` | Draft aligned to brief and site contract |
| Twin adaptation | `content-writer` | Audience/language adaptation when a twin is in scope |
| Technical review | `technical-writer` | Findings for code/config/technical artifacts when present |
| SEO review | `seo-analyst` | Scoped audit when required |
| Editorial decision | `content-manager` | Evidence-backed decision in the content handoff |
| Production release | Authorized publisher/user | Separate confirmation, execution and result record |

Each chapter follows applicable phases; parallelization depends on dependencies, risk and explicit scope.


## Chapter Loop (repeat per chapter)

### Research (when needed)
- Select research scope based on claim risk, novelty and available sources; record sources, dates and unresolved questions.
- Store any commissioned dossier in approved locations with access/retention controls.

### Index Refresh (`content-manager`)
- Verify indexes against current source files and record scan scope/date.
- Track chapter status, evidence gaps, assigned owners and review requirements.

### Chapter Upgrade (`content-writer`)
- Follow the active site schema and brief; preserve accurate existing content and canonical URLs unless authorized changes are approved.
- Include code, diagrams, FAQs, answer-first structure, comparisons and length only when relevant and required.
- Validate technical examples and quantitative claims when present; document method and limitations.

### Twin Adaptation (`content-writer`, when in scope)
- Adapt for language, locale and audience; do not require unsupported novel assets solely for differentiation.
- Verify canonical and cross-site link rules against current policy.

### Documentation Review (`technical-writer`, when applicable)
- Check code/config, metadata and documentation artifacts within assigned scope.
- Validate FAQ/schema correspondence only when those artifacts are required by the site contract.

### SEO Review (`seo-analyst`, when applicable)
- Review query/metadata/link/answer-format requirements in scope and record method, findings and evidence.
- Avoid universal numeric GEO or Information Gain gates unless the brief and canonical rubric explicitly require them.

### Editorial Decision (`content-manager`)
- Review evidence, applicable technical/SME/legal/SEO findings, rights and consent; record approve/revision/reject with rationale.
- Editorial approval does not authorize production release.

## Production Release

After editorial and applicable technical/domain reviews, emit `release_ready` only when the applicable gates are complete. Present the exact target and artifact digest to the user for production confirmation. The authorized publisher then executes under repository policy and records the result in `content-handoff.json`; commit/push approvals remain independent actions.

## Campaign Close (after final chapter)

1. Update relevant `_index.md` files and series navigation to match actual chapter status.
2. Run applicable Hugo/build/link/diagram checks and record actual command/results and limitations.
3. Refresh corpus indexes with scan scope/date, outcomes, known gaps and lifecycle states.
4. Record campaign completion; do not log publication/commit hashes unless those actions actually occurred with authorization.

## Failure Modes

- **Evidence gap**: a material claim lacks traceable support. **Mitigation:** request appropriate research, qualify or remove the claim; don't invent proof.
- **Twin adaptation changes meaning**: translated/adapted content shifts claim scope or loses an applicable qualification. **Mitigation:** compare material claims and site-specific links; record exceptions.
- **Review scope mismatch**: code/SEO/legal content receives no applicable review. **Mitigation:** assign reviewers based on content and risk; record scope and disposition.
- **Index/status drift**: indexes or handoff status do not match the actual chapter state. **Mitigation:** update relevant indexes and record actual evidence.
- **Production state inferred from editorial approval**: a chapter is marked published after review alone. **Mitigation:** require separate artifact/target confirmation and authorized publisher result.

## Output Contracts

- **`contracts/schemas/research-report.json`** when structured research is commissioned; record actual scope, sources and limitations.
- **`contracts/schemas/content-handoff.json`** per chapter; record lifecycle status, claims/source references, applicable review and release evidence.
- **`contracts/schemas/seo-audit-report.json`** when required by the scoped SEO review; include method, scope and findings.
- **`contracts/schemas/documentation-handoff.json`** when assigned technical/documentation changes are tracked structurally.
- **`contracts/schemas/content-audit-report.json`** when the campaign includes a portfolio audit; distinguish proposals from executed URL changes.

Regenerate this workflow's entry in `overlays/hugo-authority-content/workflows/README.md` when renaming or adding workflows. Run `python3 core/scripts/validate-all.py` from `agent-skills/` after any overlay change.
