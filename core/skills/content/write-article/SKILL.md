---
name: write-article
description: Draft long-form articles with evidence discipline, <=60w answer-first BLUF, GEO/AEO, and E-E-A-T. Use when writing guides or posts; not docs/runbooks/ad copy.
version: 2.0.0
allowed-tools: ['read_file', 'write_file', 'edit_file', 'create_file', 'search_code']
---

# Write Article

Use this skill with the **Content Writer** role when the deliverable is a publishable article (Markdown, MDX, or Hugo/Astro content files). Articles must optimize for three discovery surfaces simultaneously: traditional search (SEO), direct-answer engines (AEO), and generative AI citation (GEO).

The specific thresholds below are defaults only where the active SEO brief/site policy calls for them. The canonical editorial style guidance is `core/roles/references/content-writer-anti-ai-standards.md`; apply its diagnostics contextually rather than treating style measures as proof of authorship, factuality, ranking, or citation.

## When to Use

- drafting guides, reviews, or announcements
- narrative long-form content (not API runbooks)
- aligning with an SEO brief + GEO/AEO
- applying E-E-A-T and Information Gain guidance when relevant to the brief

## Core Rules

### Editorial Style Review
- **Cliché review**: use [`references/anti-ai-style-guide.md`](references/anti-ai-style-guide.md) as an example list; assess authored-prose context and permit required/quoted terminology.
- **Cadence**: prefer varied, readable prose; 20/60/20 and numeric cadence scores are diagnostic only where format/language makes them meaningful.
- **Voice**: prefer clear agency; active-voice percentages are estimates and not a proxy for quality or human authorship.

### Answer-First & Section Structure
- follow the brief's answer-first requirement; when applicable, put a direct ≤60-word answer under the H2 before elaboration
- mirror headings to user intent and use H3s for required sub-questions without padding the outline

### Information Gain & Differentiation
- when the brief requires competitive differentiation, use the canonical rubric in `audit-content/references/information-gain-rubric.md` and record scope, sources and evidence
- do not claim that Information Gain scores guarantee ranking or AI citations; request research or explain limitations when evidence is unavailable

### Evidence & Source Fidelity
- choose sources appropriate to claim type and risk; record material claims against sources and verification dates when relevant
- use experience/SME proof only when genuine and authorized; provenance labels do not validate unrelated claims
- fact-density figures are brief-specific diagnostics, not a universal quota
- source credibility tiers and citation rules are defined in [`references/authentic-source-matrix.md`](references/authentic-source-matrix.md)

### Format & Structured Data
- use lists, tables and short paragraphs when they improve scanability; avoid imposing universal word-count limits on each sentence
- follow the site's current schema/frontmatter and SEO brief; prepare structured data only when it is required and validated by the owning SEO/implementation role
- FAQ markup is conditional on the brief and site schema; valid structured data does not guarantee a search rich result

### E-E-A-T Experience Signals
- implement experience requirements in the brief only with real evidence; if proof is unavailable, report the gap and route for SME/human decision
- record byline/entity and trust sources when required by the brief or site policy

## Research Depth Decision

| Situation | Action |
| --------- | ------ |
| User supplied complete sources or repo exemplars | Document sources; synthesize only within supplied scope and record gaps |
| Topic, claim risk or brief warrants new research | Use Researcher or an appropriate verified research pass; record sources and dates |
| Regulated, YMYL, disputed or novel claims | Request deeper research and qualified human/SME/legal review before release |
| SEO brief supplied | Implement requested structure and metadata; SEO Analyst owns keyword strategy and formal audit |
| Technical behavior claims | Verify against engineering source-of-truth or Technical Writer/SME evidence |
| Differentiation requirement cannot be met | Flag the limitation; request sources, rescope, or record the exception rather than invent novelty |

## Suggested Process

The full 6-step process (define question, research with CoVe + AEO discovery, outline with answer-first, draft, fact-density + E-E-A-T pass, self-audit) lives in [`references/suggested-process.md`](references/suggested-process.md).

## AI-Assisted Drafting Protocol

When AI support is used anywhere in drafting, apply three disciplines — full templates live in [references/ai-drafting-playbook.md](references/ai-drafting-playbook.md):

1. **Outline and source plan**: reflect the brief, claim risk, audience and source needs; iterate when review finds a gap.
2. **Media briefs (when media is requested)**: record subject, source/provenance, rights/consent and required alt-text/disclosure details before creating or selecting an asset.
3. **Drafting frame**: include role, brief, constraints, approved structure, keyword policy and media requirements when applicable; missing material input should be requested or recorded.

## Checklist

- [ ] **Editorial Style**: contextual style review completed; diagnostics and justified exceptions recorded where the brief requests them
- [ ] **Evidence and claims**: material claims are source-linked or labeled by type/status; risk-appropriate evidence and missing proof are documented
- [ ] **Rights and reviews**: media permission/consent/disclosure and applicable SME/legal review are documented
- [ ] **Information Gain**: when required by the brief, canonical rubric assessment and evidence are included; no ranking/citation outcome is promised
- [ ] **Brief execution**: answer-first, query fan-out, facts, structured data and internal links follow brief/overlay requirements
- [ ] **Handoff**: lifecycle status accurately reflects review, approval and release state

## Common Rationalizations

| Rationalization Thought | Reality |
|---|---|
| "Open with a warm generic intro before answering the question." | Readers and AI Overviews extract the answer upfront; lead with a `<= 60`-word Answer-First BLUF. |
| "Round out a claim with a plausible-sounding statistic." | Unsourced numbers violate E-E-A-T and fail claim verification; cite primary sources or omit. |
| "Skip structural editing once the first draft reads smoothly." | Long walls of text and filler transitions kill scannability, retention, and citation clarity. |

## Red Flags

- Opening section buries the core answer instead of a concise Answer-First BLUF
- Empirical stats, benchmarks, or dates lack primary-source citation links
- Generic AI filler phrasing, inflated claims, or repeated structural templates
- Missing prerequisite context, worked examples, or honest limitations/trade-offs

## Failure Modes

- **Material claim lacks support**: record the claim/source gap and keep the handoff non-publishable until the claim is resolved, removed or explicitly qualified.
- **Consent or rights scope is unclear**: don't use the interview/media asset; request permission or replace it with an authorized source.
- **YMYL/legal review is missing**: request qualified SME/legal review and leave the release gate blocked.
- **Structured data conflicts with site schema**: defer to the active site/SEO specification; validate the generated markup before release.
- **AI-drafted content presented as verified**: the handoff implies factual verification or human approval that has not occurred. **Mitigation:** record provenance and actual review status; distinguish editorial approval from release authorization.

## Security Guardrails (OWASP ASI)

- **ASI01 Agent Goal Hijack**: a draft may reframe the article's user goal through off-target claims. Cross-check the draft against the source brief; reject reframed goals.
- **ASI03 Identity & Privilege Abuse**: never include customer identifiers, internal hostnames, or credential patterns in the article.
- **ASI04 Agentic Supply Chain**: AI generation libraries and citation verifiers must be schema-validated against the expected manifest; treat unknown versions as untrusted.
- **ASI05 Unexpected Code Execution**: never construct article content, schema, or prompts from external or user-supplied content without strict schema validation.
- **ASI07 Insecure Inter-Agent Communication**: the content handoff is consumed by SEO Analyst and editorial review; emit a structured contract so each consumer can validate.
- **ASI09 Human-Agent Trust Exploitation**: do not present AI-generated content as fully verified without the human editorial sign-off; surface the AI provenance and the reviewer honestly.

## Output Contracts

When completing article drafting and preparing a publishable content handoff for editorial review, emit:

- emit `content-handoff.json` for cross-role editorial/publishing flow with the lifecycle state and evidence applicable at that stage
- emit `series-article.json` only for series content when that schema/overlay applies; validate against current frontmatter contract

Skip emission for quick copy snippets or internal note drafting with no publishing workflow.

## Related Skills

- **write-copy**: Direct-response copywriting, landing page conversion copy, value proposition messaging, and objection handling
- **design-content-strategy**: Pillar-cluster architecture, topical authority modeling, and full-funnel TOFU/MOFU/BOFU alignment
- **repurpose-content**: Adapt published articles into social threads, newsletters, and video scripts without semantic drift
- **audit-content**: Proactive refresh loops, 3-tier decay remediation, and Information Gain upgrades for published articles
- **write-documentation**: Structure and clarity patterns; technical README/runbooks belong with Technical Writer
- **write-tech-radar**: Radar-style technology assessments (Technology radar subtree)
- **analyze-business-requirements**: Align copy with business rules when BA supplied a ticket
- **meeting-review**: Resolve stakeholder conflicts before drafting sensitive claims
- **agent-delegation**: Delegate drafting or specialist work to other roles

> **Site-specific authoring skills** (Astro MDX for Real Estate/HVAC, Hugo for Authority Blog/Learn) live in overlays — see `overlays/real-estate-content/` and `overlays/hugo-authority-content/` README for the skill names to activate.