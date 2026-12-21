---
name: article-creation-and-upgrade-lifecycle
description: Lifecycle for drafting, reviewing and handing off technical articles across the authority-blog and learn Hugo sites, with risk-appropriate research and separate authorized release.
version: 5.0.0
roles:
  - content-writer
  - content-manager
  - technical-writer
  - seo-analyst
  - reviewer
---

# Article Creation & Upgrade Lifecycle Workflow (`authority-blog` + `learn`)

Use this workflow when creating or upgrading technical articles across the **Authority Blog** and **Learn** Hugo sites. It selects research and validation depth from the brief, artifact type and claim risk, assigns independent editorial/technical/SEO reviews where relevant, records handoffs with structured contracts, and reserves production release for an authorized publisher/user.

---

## 1. Operating Architecture & Core Principles

The workflow operates under the twin Hugo architecture established in the `hugo-authority-team` v5.0.0 pack:

1. **The Twin Model**:
   - **Authority Blog (`authority-blog/`, `https://authority-blog.example.com/`)**: Primary English (`en`) flagship portfolio and global citation authority. Houses high-authority engineering masterclasses, practitioner proof (17+ years backend architecture), and commercial consulting pathways (`hire.md`). Optimized for generative AI engines (AEO/GEO).
   - **Learn (`learn/`, `https://learn.authority-blog.example.com/`)**: Primary Vietnamese (`vi`) technical research corpus and deep lab notes twin. Houses comprehensive technical series, Hugo Book documentation (`content/docs/`), and internal deep-research batch reports (`draft: true`).
2. **One-Way Authority Flow (`learn` $\rightarrow$ `authority-blog`)**:
   - Authority flows strictly from `learn` to `authority-blog`. Vietnamese articles on `learn` link up to the English masterclass via the standardized navigation badge:
     ```markdown
     > 🇬🇧 **Read the English version of this article on [authority-blog.example.com](https://authority-blog.example.com/posts/<slug>/)**
     ```
   - **Zero Reverse Links**: Links from `authority-blog` to `learn.authority-blog.example.com` are strictly forbidden. Any outbound link from `authority-blog` to `learn` constitutes an automatic gate failure.
3. **Canonical Independence**:
   - Every article declares `canonicalURL` on its own host domain. Never cross-canonicalize between twins (`authority-blog.example.com` points to itself; `learn.authority-blog.example.com` points to itself).
4. **Information Gain Moat**:
   - In compliance with modern anti-duplication guidelines, the English masterclass twin on `authority-blog` must provide net-new information gain (e.g., expanded production failure analyses, hardware benchmark testbeds, or international architectural trade-offs) beyond word-for-word translation.

---

## 2. Preconditions

Before initiating this workflow, the following prerequisites must be verified:

1. **Article Scope & Target Designation**:
   - Unique slug and working title determined.
   - Target site explicitly assigned: `learn` (Vietnamese deep research twin), `authority-blog` (English flagship masterclass), or a synchronized twin pair.
2. **Corpus Status & Anchor Mapping**:
   - Corpus status verified against `learn/plan/CONTENT_INDEX.md` and `authority-blog/reports/CONTENT_INDEX.md`.
   - Upward anchor mapped to at least one of the **10 Anchor Pillar Hubs** (`rules/link-topology.md`):
     1. `posts/go-microservices.md` — Go & Microservices Architecture Hub
     2. `posts/architecting-21-service-ecommerce-golang-ddd.md` — System Design & E-Commerce Hub
     3. `posts/aws-eks-vs-ecs-comparison.md` — Cloud Native & Container Infrastructure Hub
     4. `posts/banking-microservices-architecture.md` — FinTech & Core Banking Hub
     5. `posts/cloudflare-d1-durable-objects-realtime-cart.md` — Edge Serverless & Cloudflare Hub
     6. `posts/deploying-astro-on-cloudflare-full-stack-edge-architecture.md` — Modern Frontend & Edge Hub
     7. `posts/generative-ui-with-mcp-ai-native-frontend.md` — Generative UI & WebMCP Hub
     8. `posts/alipay-double-11-architecture-tps.md` — High Concurrency & Distributed Systems Hub
     9. `reading-map.md` — Sitewide Curated Learning Directory Hub (6 pillars)
     10. `hire.md` — Commercial Architecture Consulting Hub
3. **Branch & Environment Cleanliness**:
   - Working on `main` branch under development integrity mode.
   - Clean working tree with zero uncommitted drift.

---

## 3. Evidence-Based Production, Review & Release Lifecycle

The lifecycle adapts research depth and validation to the brief, artifact type and claim risk. Applicable technical checks remain required where code, configuration, calculations or diagrams are included; editorial approval, technical review, and production release are recorded as separate decisions.

```mermaid
flowchart TD
    P1[Brief and risk-appropriate research] --> P2[Draft and content handoff]
    P2 --> P3[Applicable technical and editorial reviews]
    P3 --> P4[SEO audit and site checks when applicable]
    P4 --> P5[Editorial decision and release-ready handoff]
    P5 --> P6[Explicit user confirmation for target and artifact]
    P6 --> P7[Authorized publisher executes and records result]
```


---

### Phase 1: Research As Needed

- **Owners**: `@seo-analyst` and Researcher when the brief, novelty or claim risk warrants it.
- **Skills Activated**: `conduct-research`, `optimize-seo` as applicable.
- **Input**: Topic brief, target audience, primary questions, and target site.
- **Protocol**: Select research scope and sources proportionate to material claims. Record source references, dates, uncertainty and research limitations; do not manufacture rounds, source quotas or firsthand evidence.
- **Handoff**: Emit `research-report.json` when structured research is commissioned.

---

### Phase 2: Drafting

- **Owner**: `@content-writer`.
- **Skills Activated**: site authoring skill and `write-article` as applicable.
- **Input**: Brief, authorized source material and research synthesis where supplied.
- **Protocol**: Follow the active Hugo/site schema. Include code, configuration, benchmarks, diagrams, answer-first structure, word counts and comparison tables only when relevant to the artifact or requested by the brief. Technical claims must be traceable to suitable sources; code/config artifacts require applicable validation.
- **Style**: Apply canonical style guidance contextually. Numeric cadence, active-voice and lexical checks are diagnostics, not authorship or release tests.
- **Handoff**: Emit `content-handoff.json` with accurate draft status, claims/sources and applicable evidence.

---

### Phase 3: Applicable Technical & Editorial Review

For content containing code, configuration, calculations or diagrams, a Technical Writer reviews the relevant artifacts and records scope, findings and evidence. Content Manager independently records the editorial decision against the brief, source/claim inventory, rights and applicable review results. Neither decision authorizes production release.

---


### Phase 4: SEO & Site Audit (when applicable)

- **Owner**: `@seo-analyst`.
- **Skills Activated**: `audit-technical-article`, `optimize-seo` as required.
- **Input**: Draft and applicable technical review findings from Phase 3.
- **Protocol**: Check requested answer-first/metadata/structured-data requirements; verify canonical and link topology against the active site's rules; review crawler/AI retrieval settings only when in scope. Record evidence, scope and exceptions. Validate generated code/schema artifacts using current authoritative specs.
- **Review Output**: Record actual SEO findings and report reference. SEO review does not confer editorial approval or production release authority.

---

### Phase 5: Applicable Review, Index Synchronization & Release Handoff

- **Owner**: `@reviewer` for assigned review scope; authorized publisher/user for production release.
- **Input**: Draft, editorial decision, applicable technical/SEO review findings and validated handoff.
- **Protocol**:
  1. Record review findings, disposition, identity reference, date and evidence for the assigned scope; unresolved material risks return to the owning role or qualified reviewer.
  2. Synchronize the relevant content indexes with accurate lifecycle status and review evidence.
  3. Run repository validation checks required by the site/repository workflow and record actual results; don't assert a fixed validator count.
  4. Content Manager records editorial approval or revision in `content-handoff.json`. Only an authorized publisher/user may confirm and execute production release for the exact artifact and target under repository policy.
- **Release State**: `release_ready` means applicable reviews are complete; user confirmation and publisher execution are separate subsequent steps.


---

## 4. Non-Overlapping Role Boundaries Matrix

To prevent role conflict, duplicated effort, or ambiguous accountability during swarm execution, audit responsibilities are strictly partitioned:

| Dimension / Quality Gate | Phase 2: Drafting (`@content-writer`) | Phase 3: Editorial Audit (`@content-manager`) | Phase 3: Technical Audit (`@technical-writer`) | Phase 4: SEO & Topology Audit (`@seo-analyst`) |
| :--- | :--- | :--- | :--- | :--- |
| **Research Sourcing** | Synthesizes sources appropriate to the draft | Reviews authorized SME provenance | Checks benchmark method when present | Supports research/SEO brief when commissioned |
| **Tone & Brand Voice** | Drafts to the brief; contextual style review | Reviews audience fit and voice | No audit responsibility | No audit responsibility |
| **Information Gain** | Records assessment only when required | Reviews evidence/scope when required | No audit responsibility | Advises on search evidence when requested |
| **Twin Relationship** | Adapts content for locale/site purpose | Reviews added value where twin strategy applies | No audit responsibility | Reviews canonical/link rules where applicable |
| **Code & Configs** | Includes relevant, sourced examples | No audit responsibility | Reviews syntax, versions and schemas when present | No audit responsibility |
| **Benchmarks & Math** | Uses cited data or documents original method | Reviews relevance and claim qualification | Reviews test conditions when quantitative claims are present | Reviews formatting when in SEO scope |
| **Diagrams** | Creates diagrams when useful | Reviews narrative clarity | Validates syntax when diagram is in scope | Reviews presentation where requested |
| **Answer-First** | Implements brief requirements | Reviews clarity and usefulness | No audit responsibility | Reviews requested answer format |
| **Link Topology** | Adds links relevant to brief and site | Reviews reader journey | No audit responsibility | Reviews canonical/link policy |
| **Structured Data** | Provides content data when required | No audit responsibility | Validates technical artifacts when assigned | Reviews required schema against current spec |
| **Index Synchronization** | No responsibility | Tracks editorial status | No responsibility | Records SEO findings when assigned |

### Explicit Negative Boundaries

- **`@content-writer` Does NOT**: Self-approve drafts, invent benchmark numbers, or claim unverified firsthand evidence.
- **`@content-manager` Does NOT**: Inspect Go compiler errors, validate Kubernetes manifest syntax, or perform SEO crawler sweeps.
- **`@technical-writer` Does NOT**: Rewrite narrative voice, evaluate search volume, or judge brand tone.
- **`@seo-analyst` Does NOT**: Rewrite code implementations or modify editorial storytelling.

---

## 5. Structured A2A Handoff Contracts

All phase transitions are mediated by structured JSON contracts conforming to schemas in `core/contracts/schemas/`:

```
Phase 1: Risk-Appropriate Research ─► research-report.json when commissioned
                                      │
                                      ▼
Phase 2: Drafting ───────────────────► content-handoff.json (draft/revision)
                                      │
                                      ▼
Phase 3: Applicable Reviews ─────────► editorial/technical review records
                                      │
                                      ▼
Phase 4: SEO/Site Checks ────────────► seo-audit-report.json when required
                                      │
                                      ▼
Phase 5: Editorial Decision ─────────► release_ready / needs_revision
                                      │
                                      ▼
User Confirmation + Publisher Run ──► published/scheduled/failed record
```

### 5.1 Research Handoff: `research-report.json`
- **Schema**: `core/contracts/schemas/research-report.json`
- Emit when structured research is commissioned; accurately describe actual scope, methods, sources and limitations.

### 5.2 Draft Handoff: `content-handoff.json`
- **Schema**: `core/contracts/schemas/content-handoff.json`
- Record the actual `draft_ready`/revision status, path/site, claims and source references, applicable style/research diagnostics, reviews requested and next roles. Do not invent evidence or imply approval.

### 5.3 Review And Release States
- Content Manager records editorial decision as `editorial_approved` or `needs_revision` with identity, date, rationale and evidence.
- `release_ready` means applicable review evidence is complete; it is not user confirmation.
- Use `awaiting_user_confirmation` only after presenting the exact release target and artifact digest for confirmation.
- Only `published`/`scheduled` after a separately authorized publisher/user confirms and executes; record target, identity, date, result and evidence.

---

## 6. Workflow Linkages

This lifecycle workflow serves as the core delivery engine, interconnecting with three specialized operational workflows in the `hugo-authority-team` pack:

### 6.1 `masterclass-batch-upgrade.md`
- **Purpose**: Refresh selected architecture posts based on evidence, audience value and capacity.
- **Linkage**: Uses the batch workflow to select targets and research depth; its phases follow the applicable lifecycle above.

### 6.2 `series-sync-upgrade.md`
- **Purpose**: Synchronized updates for related Hugo series content.
- **Linkage**: Applies the evidence-based lifecycle per chapter, with research depth proportionate to claims and audience.
- **Execution**: Coordinates content indexes, language/site adaptations, technical hygiene and Hugo validation when applicable.

### 6.3 `content-audit-refresh.md`
- **Purpose**: Evidence-based content-health review and remediation planning for `authority-blog`.
- **Linkage**: Selects audits, refreshes, link changes and consolidation proposals according to evidence, applicability and authorized review.

---

## 7. Failure Modes & Mitigations

| # | Failure Scenario | Detection Point | Responsible Role | Enforced Mitigation |
|---|---|---|---|---|
| 1 | **Drafting without Research Dossier** | Phase 2 Pre-check | `@content-writer` | **Block Drafting**: Author is strictly prohibited from drafting without validated `research-report.json`. |
| 2 | **Pseudo-code or Missing Context (Gate 2)** | Phase 3 Stream B | `@technical-writer` | **Blocking Rejection**: Code snippet using placeholder logic or unpinned libraries returns draft to Phase 2 for runnable code. |
| 3 | **Insufficient differentiation when required** | Editorial review | Content Manager | **Review Decision**: Record evidence gaps and revise, rescope or document an approved exception under the canonical rubric. |
| 4 | **Translation-Only English Twin** | Phase 3 Stream A | `@content-manager` | **Twin Gate Rejection**: English draft on `authority-blog` that merely translates Vietnamese notes without additional value is blocked. |
| 5 | **Reverse Authority Link (`authority-blog` $\rightarrow$ `learn`)** | Phase 4 Audit | `@seo-analyst` | **Zero-Tolerance Removal**: Any `learn.authority-blog.example.com` link on `authority-blog` triggers immediate build rejection. |
| 6 | **Cross-Site Canonicalization** | Phase 4 Audit | `@seo-analyst` | **Configuration Rejection**: Any post pointing `canonicalURL` across hosts is rejected; must be self-referential. |
| 7 | **Orphan Spoke Page (< 3 Links or Disconnected)** | Phase 4 Audit | `@seo-analyst` | **Topology Rejection**: Crawler detection of $<3$ links or missing Anchor Pillar Hub link blocks publish. |
| 8 | **Stale Corpus Indexes on Merge** | Phase 5 Sign-off | `@reviewer` | **Index Lock**: Task cannot close until `CONTENT_INDEX.md` files on both `learn` and `authority-blog` reflect new post counts and word totals. |

---

## 8. Standard 2026/2027 Alignment

This workflow strictly adheres to the repository-wide engineering standards:

- **OWASP ASI Guardrails**:
  - **ASI01 (Goal Hijack Prevention)**: Article briefs and technical scopes are strictly bound to declared Hugo taxonomy and architectural targets.
  - **ASI06 (Context Poisoning Defense)**: Generative AI summaries are strictly banned from primary research citations (Tier 1 Primary Sources $\ge 70\%$).
  - **ASI09 (Trust Exploitation Defense)**: Author credentials and practitioner claims are bound to real-world experience profiles via Schema.org `Person`.
- **Action Boundaries**: Governed by `core/policies/action-boundaries.yaml` (read/write limits strictly enforced).
- **Skill Toolbox Lock**: All workflow actions are executed exclusively by tagged roles whose Skill Toolbox lists the required skills as Primary.
- **Commit & Publish Gate**: Strictly enforces the META-RULE from `core/rules/code.md` — no automated git commits, remote pushes, or production deployments without explicit user confirmation.
