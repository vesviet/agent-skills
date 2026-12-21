---
description: End-to-end workflow for SEO analysis, deep data research, content drafting, auditing, and publishing.
---

## SEO Content Lifecycle Workflow

Use this workflow when a new content initiative is starting from a general topic — before an SEO brief even exists — and needs to go all the way through briefing, deep research, drafting, auditing, and final publication in one continuous cycle.

This workflow wraps [content-publishing](content-publishing.md): steps 1–2 here create the brief and research that `content-publishing` assumes as a prerequisite. Once the brief exists, steps 3–6 here are the same drafting → audit → publish sequence as `content-publishing` steps 3–8, just summarized — follow `content-publishing` for the detailed sub-steps, self-check items, and exact `content-handoff.json` field requirements.

### When To Use

- a new topic needs an SEO brief, deep research, and drafting in one continuous cycle
- a sprint requires end-to-end execution of a content piece
- multiple specialist roles need to collaborate from ideation to deployment

If a brief already exists and only drafting/audit/publish remain, use [content-publishing](content-publishing.md) directly instead.

### Prerequisites

- the broad topic, target audience, and business goals are defined
- the target site and content repository are known
- the publisher (user or pipeline) has deploy access to the site

### Workflow Steps

#### 1. Plan The Topic And SEO Brief

Role: **Task Planner**, **SEO Analyst**

- clarify the content intent and business outcome
- the SEO Analyst executes the SEO briefing process to produce `seo-content-brief.json`
- verify the primary keyword and internal linking strategy

#### 2. Deep Data Research

Role: **Researcher**

Use skill: `conduct-research`

- investigate the topic to gather data, statistics, competitor analysis, or expert quotes
- focus on fulfilling the E-E-A-T experience proof requirements specified in the SEO brief
- document findings and verifiable data points in `research-report.json`

#### 3. Draft, Audit, And Publish

Role: **Content Writer**, **SEO Analyst**, **Content Manager**, **Technical Lead**

Follow [content-publishing](content-publishing.md) steps 3–8: draft against the brief, self-check, SEO audit, editorial decision, then separate release confirmation and authorized publisher execution. That workflow owns the field-level requirements for `content-handoff.json`, `seo-audit-report.json`, and the publish log. This entry point prepends planning and research only.

### Checklist

- [ ] topic planned and intent clarified
- [ ] seo-content-brief.json produced with keyword and link targets
- [ ] research-report.json produced with data points and E-E-A-T evidence
- [ ] draft written per content-publishing workflow steps 3–5 (brief-aligned, self-checked)
- [ ] SEO audit and metadata produced per content-publishing workflow step 5
- [ ] Content Manager editorial decision recorded separately from user release confirmation
- [ ] applicable review findings resolved or explicitly routed before release-ready
- [ ] publisher execution and publish log recorded before marking published

### Related Workflows

- [content-publishing](content-publishing.md) — the draft-through-publish sequence this workflow hands off to after step 2
- [seo-keyword-brief](seo-keyword-brief.md)
- [content-audit](content-audit.md)
- [qa-validation](qa-validation.md)

### Related Skills

- **optimize-seo**: Audit drafts and produce SEO briefs
- **conduct-research**: Gather evidence for E-E-A-T requirements
- **write-article**: Plan, research, and draft long-form content

### Failure Modes

- **Plan without pillar**: a topic is added to the board without a pillar page anchor. **Mitigation:** every topic must declare its pillar URL and cluster position before planning begins; reject plans that cannot anchor.
- **Stale or high-impact claim**: a piece includes unsupported or time-sensitive material. **Mitigation:** verify against appropriate current sources and route regulated/YMYL claims to qualified reviewers; do not infer approval from a score or author profile.
- **Cannibalization introduced**: a refresh creates overlap with a newer URL. **Mitigation:** check cannibalization as part of the post-update SEO audit; escalate to SEO Analyst when overlap is found.

### Output Contracts

When this workflow produces a structured handoff, emit:

- **`contracts/schemas/seo-metadata.json`** — capture the title, meta, canonical, schema decisions, and the AEO/GEO audit verdict for each published piece.

### Security Guardrails (OWASP ASI)

- **ASI01 Goal Hijack**: a plan may try to reframe the user goal through off-target keyword recommendations. **Mitigation:** cross-check the plan against the source page objective; reject reframed goals.
- **ASI03 Identity & Privilege Abuse**: every published piece must declare a verified author entity and E-E-A-T evidence; reject unverified authors for YMYL topics.
- **ASI09 Human-Agent Trust Exploitation**: do not present a piece as "AI-cited" or "ranked" without evidence; surface the residual risk and the actual metrics honestly.

