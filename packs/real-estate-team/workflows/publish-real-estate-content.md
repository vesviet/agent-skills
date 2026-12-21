# Workflow: Publish Real Estate Content (`publish-real-estate-content`)

> **Workflow Version**: 5.0.0 · **Pack**: `packs/real-estate-team` · **Target Site**: `real-estate.example.com`  
> **Schema Contract**: `contracts/schemas/content-handoff.json` & `contracts/schemas/seo-audit-report.json`

---

## 1. Overview

This workflow governs the end-to-end multi-agent creation, legal vetting, GEO/AEO optimization, and edge release of editorial articles and property dossiers for the **Real Estate Portal** platform.

```mermaid
flowchart TD
    P1[Brief and risk-appropriate research] --> P2[Draft and claim/source handoff]
    P2 --> P3[Applicable editorial and legal/SME reviews]
    P3 --> P4[SEO/site audit when applicable]
    P4 --> P5[Build/preview and release-ready handoff]
    P5 --> P6[User confirmation tied to target and artifact]
    P6 --> P7[Authorized publisher executes and records result]
```

---

## 2. Execution Phases

### Phase 1: Topic Selection & SEO Brief
- **Owner**: `@task-planner` & `@seo-analyst`
- **Inputs**: Content inventory, target query/audience, business objective and site policy.
- **Actions**:
  1. Review slug, topic overlap and intent against available evidence.
  2. Use an authorized, real author/byline appropriate to the subject; do not select fictional personas.
  3. Map the topic to a pillar/category when relevant; document standalone exceptions.
  4. Identify property links only where they are relevant and verified.
- **Output**: Brief with audience, scope, sources, applicable data/review needs and metadata requirements.

### Phase 2: Research & Drafting
- **Owner**: `@content-writer` (with Researcher/SME when warranted)
- **Skills**: `write-real-estate-astro-data`, `write-article` as applicable.
- **Actions**:
  1. Follow the active frontmatter/component contract.
  2. Apply answer-first structure, length, comparison or legal checklist requirements when called for by the brief/site schema.
  3. Source material claims appropriately; don't invent quantitative facts or legal advice.
  4. Add relevant, verified property links; preserve rights, consent and disclosure scope for media/interviews.
- **Output Artifact**: Markdown/MDX draft and `content-handoff.json` at `draft_ready` or applicable review state.


### Phase 3: Applicable Editorial & Domain Reviews
- **Editorial Review (`@content-manager`)**:
  - Review the brief, claim/source inventory, permission scope, factual gaps and editorial requirements.
  - Record `editorial_decision` with status, identity, timestamp, rationale and evidence in `content-handoff.json`.
  - Editorial approval does not authorize release.
- **SME / Legal Review (when required)**:
  - Route housing-law, contract, deposit/escrow or other regulated claims to Vietnam Legal Counsel or an appropriately qualified reviewer.
  - Record reviewer role, disposition, timestamp, findings and evidence; technical edit review is not legal sign-off.
- **State**: Keep draft/review status while applicable blockers are pending; record approvals separately.

### Phase 4: SEO/Technical Audit When Applicable
- **Owner**: `@seo-analyst` and assigned technical reviewer
- Review applicable answer-first, structure, Schema.org graph, overlay fields, internal links and claims against the brief/site policy.
- Record scope, date, evidence and findings; do not claim ranking or feature eligibility.
- **Output**: `seo-audit-report.json` when required.

### Phase 5: Build/Preview & Release-Ready Handoff
- **Owner**: `@reviewer` (verification), **Content Writer** (handoff)
- Run applicable MDX/build/preview checks and report exact command/result.
- Validate status and evidence; no commit, merge, push or deployment occurs in this phase.
- Set `release_ready` only after applicable reviews are complete; include the artifact revision/digest and release target.

### Phase 6: User-Confirmed Production Release
- **Owner**: Authorized Publisher or User
- Present target URL/site, exact revision/digest, editorial decision, outstanding risks and recovery path for explicit user confirmation.
- After confirmation, the authorized publisher executes under action-boundary policy and records identity, target, timestamp, result and evidence in `publication_record`.
- Without confirmation, keep status at `release_ready` or `awaiting_user_confirmation`; do not mark `published`.
