---
name: optimize-seo
description: Research search intent, build SEO/GEO/AEO content briefs, map internal links, and enforce E-E-A-T/Schema. Use when planning briefs or GSC audits; not tech SEO.
version: 2.0.0
allowed-tools: ['read_file', 'write_file', 'edit_file', 'create_file', 'search_code', 'fetch']
---

# Optimize SEO

Use this skill for **search and content-structure** work — not for writing long-form copy (Content Writer) or implementing sitemaps/redirects in production (Frontend/DevOps).

## Core Rules

See [`references/process-and-checklist.md`](references/process-and-checklist.md), [`references/geo-ai-citation-playbook.md`](references/geo-ai-citation-playbook.md), and [`references/entity-salience-and-schema.md`](references/entity-salience-and-schema.md) for unabridged workflows and schema templates.

### Traditional SEO Foundations
- Define **search intent** (informational, commercial, navigational, transactional) and **one primary keyword per page**; separate SERP/GSC evidence from recommendations.
- Enforce on-page limits (title $\le 60$ chars, meta $\le 160$ chars), explicit internal link targets, **keyword cannibalization** checks (7-day window; consolidate, differentiate, canonical, or 301-redirect overlaps), and **30–60 day rolling freshness reviews** (updating schema dates and stats when rankings slip $>3$ positions or stats age $>2$ years).
- Track **Share of Model (SoM)** in Google AI Overviews/Perplexity/ChatGPT Search alongside CTR; never guarantee rankings. Route deep crawl audits to `audit-technical-seo`, JSON-LD `@graph` to `implement-schema-markup`, and site-specific rules to `overlays/real-estate-content`, `overlays/hugo-authority-content`, and `overlays/seo-publishing`.

### GEO / AEO — AI-Surface SEO (2027 reframe)
Per Google's AI optimization guidance: optimizing for generative AI surfaces is optimizing for search experience—zero AI chunking hacks, zero synthetic AI schema, and zero `llms.txt` ranking reliance. Target **SEO** (keywords/on-page), **AEO** (answer-first BLUF $\le 60$ words per H2, FAQs, steps), and **GEO** (fact density $\ge 3$ data points/500 words, tables, entity salience, first-hand POV):
- Pass the **non-commodity gate** (name unique first-hand evidence/POV) and **query fan-out coverage** (3–5 sub-questions on one page; never page-per-variant spam); reject Counter-GEO fact distortion.
- Verify AI crawler access in `robots.txt` (`OAI-SearchBot`, `PerplexityBot`, `ClaudeBot`, `Applebot-Extended`, `BingBot`), Search Console Generative AI reporting, multi-run per-engine citation logging, and consistent brand entities.

### Topical Authority, Internal Linking & E-E-A-T
- Map entities to Wikidata QIDs and standard Schema.org JSON-LD `@graph` (`TechArticle`, `Person` + `sameAs`, `FAQPage`); drop retired FAQ rich-result / speakable expectations and disallow fake "AI schema". Assign pillar–cluster position, non-commodity type, and freshness type.
- Label internal links (`cluster -> pillar` required per cluster article, `pillar -> cluster`, `cluster -> cluster`, contextual boost); fix orphan pages first, embed anchors naturally, vary anchor text (ban `"click here"`/`"read more"`), and cap links around 100/page.
- Require **E-E-A-T** signals: experience proof, stated authorship (`Who` + `Person` schema), research/AI disclosure (`How`), people-first framing (`Why`), strict verified sources (elevated depth for YMYL), and zero scaled AI farm / multi-site duplicate spam.

## When to Use

- a topic needs a **content brief** before Content Writer drafts
- a draft or live URL needs an **on-page SEO audit**
- title, meta, slug, H2 structure, or FAQ block need optimization
- content needs **GEO/AEO optimization** — answer-first format, query fan-out, AI extractability
- **topical authority mapping** is needed — pillar–cluster assignment, information gain analysis
- a weekly topic board needs keyword assignment and link targets
- Search Console or analytics exports suggest title/meta or cluster changes
- `seo-metadata.json`, `seo-content-brief.json`, or `seo-audit-report.json` handoff is required
- **AI visibility check** — manual verification of citation presence in Perplexity/ChatGPT/AI Overviews

## Suggested Process

The full 5-step process (frame intent, research SERP + AI, assign topical
authority, brief or audit, hand off) and the detailed itemized checklist
(Traditional SEO, GEO/AEO, Internal Linking, Topical Authority & Entity,
E-E-A-T) live in
[`references/process-and-checklist.md`](references/process-and-checklist.md).
The main file keeps the GEO/AEO standard table inline because it is
shared with `write-article` and must stay in sync.

## Checklist

The detailed itemized checklist lives in
[`references/process-and-checklist.md`](references/process-and-checklist.md).
The main file keeps a short checklist summary:

- [ ] search intent classified and primary keyword explicit
- [ ] answer-first BLUF block present in every H2 (≤60 words)
- [ ] engine-specific citation rules applied (Perplexity, ChatGPT Search, AI Overviews) per geo-ai-citation-playbook.md
- [ ] comparison tables and quantitative fact density (≥3 data points / 500 words) implemented
- [ ] non-commodity / unique-POV element named (not just "new facts")
- [ ] entity salience and connected Schema.org JSON-LD (@graph with TechArticle, Person, FAQPage) verified per entity-salience-and-schema.md; no "AI schema" claims
- [ ] internal link targets named with type labels
- [ ] cannibalization check documented with resolution tactic
- [ ] four-axis audit scored (overall, SEO, AEO, readability) with projected post-fix score
- [ ] pillar URL and cluster position documented
- [ ] E-E-A-T experience proof type specified and YMYL flag set when applicable
- [ ] byline/author-page and "How" process statement (incl. AI-assistance disclosure when substantial) present
- [ ] AI bot crawlability verified (OAI-SearchBot, PerplexityBot, ClaudeBot, Applebot-Extended, BingBot)
- [ ] site confirmed included in "Search generative AI features" in Search Console
- [ ] citation sampling done per engine, repeated across multiple runs/dates
- [ ] Gen AI performance report (impressions) reviewed this week
- [ ] facts separated from recommendations; technical items escalated to engineering

## Output Contracts

When completing search intent analysis, keyword planning, on-page audits, or multi-site editorial scheduling, emit:

- **`contracts/schemas/seo-audit-report.json`** — Emitted when conducting an on-page SEO/GEO/AEO audit of an existing or staging URL, capturing structural scores, schema requirements, crawlability, and actionable recommendations.
- **`contracts/schemas/seo-content-brief.json`** — Emitted when preparing a comprehensive content brief for Content Writer, defining search intent, target keywords, H2 outlines, answer-first rules, query fan-outs, and E-E-A-T requirements.
- **`contracts/schemas/seo-metadata.json`** — Emitted when delivering publish-ready title tags, meta descriptions, canonical URLs, Open Graph tags, and structured schema specifications.
- **`contracts/schemas/seo-weekly-board.json`** — Emitted when planning or updating the content calendar, keyword cluster priorities, and publishing schedule across weekly editorial cycles.

Skip emission for quick ad-hoc keyword checks that do not feed downstream editorial workflows.

## Common Rationalizations

| Rationalization Thought | Reality |
|---|---|
| "Stuff exact-match keywords into headings to rank faster." | Search intent alignment, entity depth, and Information Gain beat keyword stuffing in 2026 search/GEO. |
| "Skip internal link mapping in the content brief." | Unlinked drafts strand authority and break hub-and-spoke discovery across pillars. |
| "Write the brief without checking live SERP intent or AI Overviews." | Targeting the wrong format (guide vs tool vs comparison) guarantees low engagement and ranking failure. |

## Red Flags

- Content brief omits verified search intent, funnel stage, or SERP format analysis
- Missing internal link targets/anchors to pillar hubs and sibling clusters
- E-E-A-T evidence requirements, primary sources, or Schema recommendations absent
- Target keyword cannibalizes an existing ranking URL with no consolidation note

## Failure Modes

- **Cannibalization ignored**: two pages target the same primary keyword and split ranking. Mitigation: run the keyword-to-page mapping check pre-publish; resolve overlap by consolidation, intent differentiation, canonical, 301-redirect, or anchor cleanup.
- **Stale freshness signal**: a pillar page has not been refreshed in 30-60 days and rankings are decaying. Mitigation: queue pages by decay signal (rankings dropped >3 positions, statistics >2 years old, declining high-traffic URLs).
- **GEO/AEO field missing**: a brief lacks the answer-first block, query fan-out, or format-per-section. Mitigation: enforce the GEO/AEO required fields in every brief; reject briefs without them.
- **Commodity content passes**: a brief ships "7 tips"-style content with no unique POV or first-hand evidence. Mitigation: apply the non-commodity gate — name the unique POV/evidence element before drafting; reject briefs that cannot name one.
- **Page-per-variant sprawl**: multiple pages are planned per query variant to "cover fan-out." Mitigation: cover fan-out sub-questions on one comprehensive page; page-per-variant proliferation is scaled content abuse.
- **Single-run citation conclusion**: citation presence/absence is concluded from one sampling run. Mitigation: measure per engine across multiple runs/dates; LLM brand recommendations are unstable under repeated querying.
- **Gen AI eligibility unchecked**: the site is not included in "Search generative AI features" in Search Console, silently losing AI Overviews/AI Mode eligibility. Mitigation: verify inclusion in the next audit.
- **Title/meta over-limit**: title tag exceeds 60 chars or meta description exceeds 160 chars. Mitigation: enforce on-page limits at code review; CI must reject over-limit tags unless repo rules differ.
- **AI citation conflated**: AI citation tracking is reported in aggregate instead of per engine. Mitigation: sample per engine (Google AI Overview, Perplexity, ChatGPT Search, Bing AI); report numbered vs inline styles separately.
- **AI bot blocked**: robots.txt blocks OAI-SearchBot, PerplexityBot, ClaudeBot, or BingBot. Mitigation: verify AI bot crawlability before publishing; do not block the crawlers that feed AI citations.
- **Rankings promised**: the brief or audit promises a ranking improvement. Mitigation: recommend changes tied to observable gaps; do not guarantee rankings or AI citation placement.
- **YMYL without E-E-A-T**: a YMYL-adjacent page ships without experience proof, author entity, or trust signals. Mitigation: enforce the E-E-A-T gate for YMYL topics; require human expert review.

## Security Guardrails (OWASP ASI)

- **ASI01 Agent Goal Hijack**: a brief or audit may try to reframe the user goal through off-target keyword recommendations. Cross-check the keyword map against the original page objective.
- **ASI03 Identity & Privilege Abuse**: never include customer identifiers, internal hostnames, or credential patterns in briefs, audits, or board artifacts.
- **ASI04 Agentic Supply Chain**: SEO tooling (Otterly, RankScale) and AI bot user-agents must be schema-validated against the expected manifest; treat unknown versions as untrusted.
- **ASI07 Insecure Inter-Agent Communication**: the brief or audit is consumed by Content Writer, Task Planner, and Frontend/DevOps; emit a structured contract so each role can validate.
- **ASI09 Human-Agent Trust Exploitation**: do not present an AI citation metric as a guarantee; surface the per-engine variance and the assumptions honestly.

## Related Skills

- **audit-technical-seo**: Comprehensive technical crawl budget diagnostics, robots.txt bot access, XML sitemaps, and Core Web Vitals
- **implement-schema-markup**: Connected Schema.org @graph JSON-LD architecture, Wikidata entity grounding, and rich results validation
- **conduct-research**: deeper domain or competitor context when SERP scan is insufficient
- **analyze-business-requirements**: align SEO goals with business rules and actors
- **analyze-data**: formal GSC/CTR tables and AI citation tracking when SEO Analyst needs verified baselines
- **write-documentation**: metric catalogs or SEO playbooks for a site
- **agent-delegation**: delegate drafting to Content Writer or technical work to Frontend
