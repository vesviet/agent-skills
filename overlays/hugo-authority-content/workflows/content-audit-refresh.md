---
name: content-audit-refresh
description: Evidence-based workflow for auditing content health, improving applicable schema/link issues, refreshing selected content and reviewing consolidation proposals.
version: 1.0.0
roles:
  - seo-analyst
  - content-writer
  - content-manager
  - backend-developer
---

# Content Audit & Refresh Workflow (`authority-blog`)

This workflow guides maintenance sprints using observed content-health signals. Select audit scope and remediation from evidence, business goals and capacity; thresholds prioritize human review and do not automatically authorize rewriting, redirects or retirement.

## When to Use

Use this workflow during quarterly maintenance sprints or content remediation campaigns when `authority-blog` articles require schema fixes, technical depth expansion, orphan elimination, or consolidation.

## Preconditions

- Use a current content inventory and document the scan scope/date.
- Review link-topology and brand requirements where applicable.

## Roles

| Sprint | Owner Roles | Deliverable & Review Focus |
|---|---|---|
| Audit & Baseline | `seo-analyst`, `content-writer`, `content-manager` | Scoped findings and evidence; apply schema/answer formats when required |
| Content Refresh | `content-writer`, `reviewer` | Selected updates justified by source and audience need |
| Link Review | `seo-analyst`, `content-writer`, `content-manager` | Relevant link/canonical corrections with documented exceptions |
| Consolidation Proposal | `content-manager`, `seo-analyst`, implementation owner | Evidence, URL map, impact, approval and recovery plan; no automatic redirects |


## 4-Sprint Execution Workflow

### Audit & Baseline

Role: `seo-analyst`, `content-writer`, `content-manager`

1. Inventory applicable schema/content issues and record the current scan scope.
2. Add answer-first summaries only where the brief, user intent and site policy benefit from them.
3. Validate the relevant site schema and record actual findings; fix material errors and document exceptions.

### Content Refresh

Role: `content-writer`, `reviewer`

1. Select refresh targets from documented performance, freshness, accuracy and audience signals.
2. Add or update examples, code, diagrams or quantitative analysis only when relevant and supported by sources.
3. Have a qualified reviewer validate technical material where applicable; preserve uncertainties and limitations.

### Link Review

Role: `seo-analyst`, `content-writer`, `content-manager`

1. Review orphan/canonical/internal-link reports with scope, crawl date and site architecture.
2. Add contextual links where they help reader navigation and follow the relevant pillar topology.
3. Record exceptions and verify actual link destinations after edits.


### Consolidation Proposal & Authorized Implementation

Role: `content-manager`, `seo-analyst`, implementation owner

1. Review consolidation/retirement proposals using evidence, URL mapping, traffic/backlink impact and replacement options; word count alone does not determine action.
2. Select redirect status and implementation based on destination/temporary intent and current site policy; document the rationale and recovery plan.
3. Run applicable build, alias and link checks; record actual results and limitations.
4. Obtain explicit owner/policy approval for URL changes. Authorized publisher/implementation owner executes only after any required user release confirmation; editorial approval alone is insufficient.

## Checklist

- [ ] selected audit scope and schema/content checks documented
- [ ] answer-first or structured-data changes applied only where applicable
- [ ] refresh targets and updates supported by current sources and audience value
- [ ] links reviewed against current site architecture; exceptions documented
- [ ] consolidation/redirect proposals include evidence, URL mapping, impact and recovery plan
- [ ] applicable build/alias/link checks run and actual results recorded
- [ ] separate owner approval and user release confirmation obtained before any authorized production change

## Failure Modes

- **Schema/content checks applied too broadly**: optional fields or answer formats are imposed across all legacy content. **Mitigation:** validate against active site schema and brief; document scope and exceptions.
- **Refresh adds unsupported depth**: code, data or examples are added only to increase length. **Mitigation:** require source support, technical review when relevant, and reader value.
- **Link review misses material issues**: stale destinations or relevant topology gaps remain. **Mitigation:** record crawler scope/date and verify destinations; treat signals as review inputs.
- **Redirect selected without intent analysis**: consolidation changes an URL without evidence or recovery plan. **Mitigation:** document destination intent, URL map, impact, approval and rollback/recovery path before implementation.
- **Unconfirmed production change**: redirect or content release proceeds without required user confirmation. **Mitigation:** keep confirmation separate from editorial approval and commit approval; authorized publisher executes under policy.


## Output Contracts

When this workflow produces a structured handoff, emit:

- **`contracts/schemas/seo-audit-report.json`** — capture scoped findings, evidence and decisions when a structured SEO audit is required.
- **`contracts/schemas/coordination-plan.json`** — when coordinating assigned link-review work, capture scope, URL mappings and owners.
- **`contracts/schemas/deployment-plan.json`** — when an approved implementation is planned, capture target, URL decisions, recovery steps and authorization evidence.
