---
name: masterclass-batch-upgrade
description: Batch workflow for refreshing selected technical posts across learn and authority-blog using evidence-based scope and applicable review.
version: 1.0.0
roles:
  - seo-analyst
  - content-writer
  - reviewer
  - content-manager
---

# Masterclass Batch Upgrade Workflow (`learn` + `authority-blog`)

This workflow coordinates batch refreshes of technical posts on `learn` and `authority-blog`. Choose targets and research depth from documented evidence, business priorities and capacity; upgrades preserve accurate existing substance and do not manufacture research metrics or proof.

## Preconditions

- Target batch list defined (20 posts, numbered e.g. 71–90 for Batch 6).
- Content indexes refreshed: `learn/plan/CONTENT_INDEX.md`, `authority-blog/reports/CONTENT_INDEX.md`.

## Batch Refresh Workflow

### Step 1: Scope & Research As Needed
- Define the target list, refresh goals and current corpus snapshot.
- Use targeted research for material, novel or changing claims; record source scope, dates and limitations.

### Step 2: Record Internal Research Notes (if commissioned)
- Store notes in the approved internal location and mark non-public artifacts as drafts.
- Keep research notes distinct from public content; do not invent rounds or source counts.

### Step 3: Refresh Selected Posts (`content-writer`)
For each target post:
- Follow the active site schema and scoped brief; preserve existing accurate substance and URL unless an owner authorizes a change.
- Include production-grade code, diagrams, quantitative comparisons or answer-first blocks when relevant and required.
- Source claims and record applicable technical validations; do not add unsupported material to meet a length or gate quota.

### Step 4: Sync Twin Sites (`content-writer`, when applicable)
- Adapt content for the audience and language of each site; preserve useful added value without requiring unsupported novelty.
- Verify canonical and cross-site linking against the active site policy.

### Step 5: Review, Index & Handoff
- Content Manager records editorial decision; Technical Writer/Reviewer records assigned technical findings.
- SEO Analyst records applicable SEO/link findings and evidence.
- Refresh relevant indexes with accurate lifecycle status; run required repository checks and record results.
- Set `release_ready` only when applicable reviews are complete. Authorized publisher/user confirmation and execution remain separate.


### Failure Modes

- **Insufficient source traceability**: a technical claim lacks a suitable source or method. **Mitigation:** record the gap and request research or qualify/remove the claim.
- **Internal research notes exposed**: a private research artifact is marked public. **Mitigation:** preserve access boundaries and draft status according to site policy.
- **Refresh adds unsupported content**: new code, metrics or examples lack evidence. **Mitigation:** validate the artifact when applicable and remove unsupported claims.
- **Twin drift**: adapted content changes material meaning or violates site linking rules. **Mitigation:** review semantic fidelity, audience fit, canonical and cross-site links.
- **Indexes or lifecycle status stale**: handoff status does not match completed work. **Mitigation:** update indexes and record actual review/release evidence.

### Output Contracts

When structured handoffs are produced, emit:

- **`contracts/schemas/research-report.json`** when research is commissioned, capturing actual scope, methods, citations and limitations.
- **`contracts/schemas/content-handoff.json`** per draft/refresh, capturing status, claim/source evidence, applicable review records and separate release fields.
- **`contracts/schemas/seo-audit-report.json`** when required by the assigned SEO audit, with scope, findings and evidence.
