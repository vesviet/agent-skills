---
name: publish-real-estate-content
description: Content production workflow for the real-estate portal, from brief through editorial approval and separately authorized release.
version: 1.1.0
roles:
  - content-writer
  - seo-analyst
  - content-manager
---

# Publish Real Estate Content Workflow

This workflow standardizes the weekly sprint cadence for the real estate portal.

## 7-Day Content Mix Guardrails
Before beginning a sprint, the `Task Planner` or `Content Manager` must ensure:
- **Balance**: Mix of guides, neighborhood comparisons, trust-safety, and market data.
- **Cannibalization**: No repeated primary keyword intent within 7 days.
- **Link Equity**: At least 1 post/week strengthens links to high-value property listing pages.
- **Trust Maintenance**: At least 1 post/week in scam/trust category.

## Production Flow

### Step 1: SEO Briefing (`seo-analyst`)
- Consume target keywords and generate `seo-content-brief.json`.
- Specify the target intent, relevant sources, review/data requirements, and any conditional word-count or structured-data requirements.

### Step 2: Research & Outline (`content-writer` / `researcher`)
- Consult sources appropriate to the claims, jurisdiction and date; record references and capture/verification dates for changing facts.
- Do not use interview material unless consent covers recording/attribution/reuse; flag unavailable evidence rather than inventing it.

### Step 3: Drafting (`content-writer`)
- Use the overlay's current frontmatter/components; meet length/link targets only when the brief and site requirements call for them.
- Perform contextual style review; record relevant claim/source and media rights/consent evidence.
- Leave unsupported legal/property claims unresolved for qualified review; don't fabricate data.

### Step 4: Internal Link Insertion (`content-writer`)
- Add contextual links required by the brief and verified against the site.
- Affiliate links are optional only where allowed, clearly disclosed, and not inappropriate to the article's trust/safety purpose.

### Step 5: Schema & Metadata Verification (`seo-analyst`)
- Verify required frontmatter and structured data against the current site schema; include optional markup only when supported.
- Audit claims, intent, link integrity and the brief's requested answer formats; record scope/date/findings.
- Emit `seo-audit-report.json`; SEO audit does not approve editorial or production release.

### Step 6: Content Manager Editorial Approval
- Review the SEO audit, source/claim inventory, consent/rights, and applicable SME/legal findings.
- Record editorial approval or revision in `content-handoff.json`.
- Editorial approval does not authorize deployment, commit or push.

### Step 7: Authorized Release
- Present the reviewed artifact revision, target URL and known risks to the authorized publisher/user.
- Obtain explicit user confirmation for a production release.
- The authorized publisher/deployer runs the approved release process and records result and evidence in the handoff and weekly log.
- Do not commit, push or deploy unless the specific action is approved under repository policy.

### Failure Modes

- **Intent collision signal**: overlapping topics are reviewed against query, locale, evidence and performance; log a plan rather than enforce a universal seven-day rule.
- **Non-applicable format requirement**: answer-first/component/word-count isn't required by the brief or site schema. **Mitigation:** document applicability and use the overlay's actual frontmatter/component contract.
- **Unverified property/legal claim**: price, deposit, title or legal assertion lacks a source or qualified review. **Mitigation:** keep out of release-ready state until sourced and reviewed by the appropriate SME/Legal Counsel.
- **Inappropriate affiliate use**: commercial link is hidden or inappropriate to a trust/safety post. **Mitigation:** require clear disclosure and omit affiliate links where they conflict with purpose or policy.

### Output Contracts

When this workflow produces a structured handoff, emit:

- **`contracts/schemas/seo-content-brief.json`** from Step 1, capturing the H2 outline, the answer-first guidance, the FAQ, the internal-link targets, the word-count band, the GEO/AEO fields, the schema requirements, and the E-E-A-T gates.
- **`contracts/schemas/seo-audit-report.json`** from Step 5, capturing the four-axis scores (overall, SEO, AEO, readability) and the projected post-fix score.
- **`contracts/schemas/content-handoff.json`** from Step 6, capturing lifecycle status, source/claim evidence, Content Manager editorial decision, applicable SME/legal/rights reviews and any release authorization/result at the appropriate stage.