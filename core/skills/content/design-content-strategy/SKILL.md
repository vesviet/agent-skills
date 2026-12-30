---
name: design-content-strategy
description: Architect site pillar-cluster taxonomies, TOFU/MOFU/BOFU funnels, Information Gain, and decay triage. Use when planning content portfolios; not single posts.
version: 2.0.0
allowed-tools: ['read_file', 'write_file', 'edit_file', 'create_file', 'search_code']
---

# Design Content Strategy

Use this skill with the **Content Manager** role to architect, govern, and optimize a website's content portfolio. Align topical structure and audience journeys with business goals, capacity and evidence; use the canonical Information Gain rubric when required, triage content-health signals for human review, and plan safe multi-channel distribution.

## When to Use

- architecting site-wide content taxonomies, pillar-cluster hierarchies, and Silo internal linking
- map production to the full audience journey; portfolio mix is selected for business goals, audience evidence, site stage and capacity
- build prioritized editorial calendars with documented assumptions and review cadence
- assess Information Gain only when competitive differentiation is in scope, using the canonical rubric and evidence
- triage portfolio health signals for human review; do not treat signals as automatic rewrite, redirect or retirement instructions
- designing omnichannel distribution loops with strict semantic drift prevention

## Core Rules

### Pillar-Cluster Architecture
- model core topics with hub/cluster relationships where they support audience journeys and site structure
- apply internal-link patterns appropriate to the content's assigned role; record exceptions rather than enforcing a universal topology
- map entities to canonical knowledge sources when relevant to the content/site

### Funnel Lifecycle Balance (TOFU / MOFU / BOFU)
- **Portfolio mix**: select an allocation appropriate to business goals, audience evidence, site stage and capacity; record rationale and review it against performance data
- assets may guide readers to relevant next steps where that serves audience needs and business goals

### Information Gain (When Required)
- when competitive differentiation is part of the brief, use the canonical rubric to record score, rubric/version, scope, sources, evidence and limitations; see [`references/information-gain-and-decay-triage.md`](references/information-gain-and-decay-triage.md)
- do not reject a topic/draft solely due to an inapplicable numeric score; record limitations and rescope or request human decision if evidence is insufficient
- never claim the score guarantees ranking or AI citations

### Portfolio Health & Decay Triage
- monitor performance, citation visibility and factual freshness using documented scope, baselines, sources and comparison windows
- set review targets based on impact and capacity; thresholds signal human review and never automatically trigger rewriting, redirects or decommissioning
- URL consolidation or retirement requires owner/policy approval, impact evidence and a recovery plan where feasible

### Safe Multi-Channel Distribution & Semantic Drift Prevention
- design distribution flywheels converting published pillar assets into social threads, newsletters, and video scripts per [`references/distribution-loops-and-drift-prevention.md`](references/distribution-loops-and-drift-prevention.md)
- review derivatives for material claim/qualification drift; external publication remains a separate authorized action
- enforce canonical URL attribution and UTM tracking governance across all distribution channels

## Suggested Process

1. **Entity & Domain Modeling**: Audit domain focus, identify target audience segments, and map primary knowledge graph entities per [`references/pillar-cluster-and-funnel-playbook.md`](references/pillar-cluster-and-funnel-playbook.md).
2. **Architect Pillar-Cluster Taxonomy**: Structure core pillar hubs and cluster spokes; specify Silo internal linking patterns and URL path schemas.
3. **Map Audience Journey & Portfolio Mix**: categorize topics into TOFU/MOFU/BOFU and select a mix justified by business goals, audience and capacity; record assumptions and review cadence.
4. **Assess Differentiation When Required**: Use the canonical Information Gain rubric when the brief calls for competitive analysis; document evidence, scope and limitations.
5. **Sequence Editorial Calendar**: Construct calendar with assigned writers, deadlines, format specs, and publishing cadences appropriate to capacity.
6. **Triage Portfolio Health**: Review documented performance/freshness signals; assign human review targets and route irreversible URL actions for explicit approval.
7. **Plan Distribution**: Map repurposing matrices; verify that derivatives preserve material trade-offs, constraints and safety context.

## Checklist

- [ ] pillar-cluster relationships and internal links reviewed where applicable
- [ ] entity/source bindings reviewed where relevant
- [ ] funnel mix rationale documented against goals, audience evidence, site stage and capacity
- [ ] next-step pathways included where they serve the audience
- [ ] Information Gain assessment completed when required by the brief; rubric evidence and limitations documented
- [ ] editorial calendar and owners fit documented goals, assumptions and capacity
- [ ] portfolio health signals reviewed with scope and evidence; response targets assigned
- [ ] URL consolidation or retirement decisions have required approval and recovery planning
- [ ] topic overlap/cannibalization reviewed; consolidation or redirect proposed only when evidence supports it
- [ ] distribution plan recorded for priority assets and channels in scope
- [ ] derivative review preserves material claims, constraints and caveats
- [ ] canonical URL and UTM tracking configured where applicable

## Output Contracts

When completing portfolio strategy planning, lifecycle audits, or editorial calendar allocations, emit:

- **`contracts/schemas/content-audit-report.json`** — Portfolio-wide or URL-level audit classifications, ROT actions (keep, refresh, consolidate, redirect, retire), decay tier flags, and SLA remediations. Set `contract_type: content-audit-report`.
- **`contracts/schemas/seo-weekly-board.json`** — Sprint topic planning boards, internal link targets, primary keyword assignments, and publishing cadences.
- For human-readable deliverables, author `content-strategy.md` (pillar architecture, audience journey, governance rules) in the target workspace.

## Common Rationalizations

| Rationalization Thought | Reality |
|---|---|
| "Publish more standalone posts without a pillar-cluster map." | Isolated posts cannibalize each other and fail to build topical authority across funnel stages. |
| "Copy competitor outlines verbatim to capture the keyword." | Zero Information Gain gets filtered out by search rankers and AI answer engines alike. |
| "Defer decay triage indefinitely while chasing new topics." | Pruning and refreshing aging winners often delivers higher ROI than unranked new drafts. |

## Red Flags

- SEO or structured-data review missing when the brief/site policy requires it
- content repurposed without checking material claim, permission or context changes
- no keyword/intent validation when search strategy is in scope

## Failure Modes

- **Commodity summary without a reader benefit**: assess audience need and evidence; add meaningful differentiation when the brief requires it, otherwise rescope or explain limits.
- **Unstructured flat content**: use a topic hierarchy and internal links where they support navigation and site architecture.
- **Portfolio imbalance**: compare the observed mix with goals, audience needs and capacity; adjust deliberately rather than enforcing a universal ratio.
- **Unmonitored content health**: review documented signals on an agreed cadence; treat alerts as triage inputs, not automatic changes.
- **Semantic drift in distribution**: review derivatives for changed claims, lost constraints or omitted material caveats.

## Security Guardrails (OWASP ASI)

- **ASI01 Agent Goal Hijack**: ensure content strategy aligns with authentic organizational mission; reject competitor-driven scope drift.
- **ASI03 Identity & Privilege Abuse**: protect internal roadmap secrets, unreleased telemetry, and customer metrics in strategy plans.
- **ASI07 Insecure Inter-Agent Communication**: emit machine-readable contracts (`content-audit-report.json`, `seo-weekly-board.json`) for seamless handoffs to Writers and SEO Analysts.
- **ASI09 Human-Agent Trust Exploitation**: enforce authentic practitioner SME bylines and verifiable source citations; strictly prohibit synthetic author personas.

## Related Skills

- audit-content: Evidence-based refresh execution on individual URLs, claim review and content-health triage
- **write-article**: Long-form editorial drafting executed by Content Writer
- **write-copy**: High-conversion landing page copy, value propositions, and sales funnel copy
- **optimize-seo**: Keyword intent analysis, on-page briefs, and Schema.org `@graph` specifications
- **repurpose-content**: Draft channel-native variants for omnichannel distribution loops
- **analyze-data**: Telemetry baselines, GSC traffic decay modeling, and AI Share of Voice tracking