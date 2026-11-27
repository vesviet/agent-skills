# Real Estate Content Overlay

This overlay contains content-specific extensions for the Real Estate Portal and HVAC Portal Astro content trees, enforcing the 5-Pillar Content Strategy (Intelligence, Information, Insights, Neighborhoods, Integration).

## Included Components

### Rules
- `rules/content-schema.md`: Strict Astro frontmatter schema (`unique_angle`, `anti_slop_gate`), enforcing `<AnswerFirst>` component over blockquotes.
- `rules/seo-baseline.md`: GEO/AEO baseline standards (1,400+ words, answer-first ≤60w, fact density ≥3 data points/500w, minimum 4-8 internal links).
- `rules/affiliate-links.md`: Link cloaking automation (`/go/partner`), placement guidelines (max 2 per article, prohibited in trust/scam content).

### Skills
- `skills/write-real-estate-astro-data`: Drafting skill integrating 4 core templates (Market Radar, Guide, Scam Alert, Neighborhood) and E-E-A-T Experience Proof requirements.

### Workflows
- `workflows/publish-real-estate-content.md`: 6-step content production workflow and 7-day mix guardrails.

### Config
- `config/collections.md`: Site roots, corpus inventory, category-folder convention, Zod schemas, gate coverage, author registry.

## Corpus Index

The overlay consumes — and must stay consistent with — the per-repo content indexes:

- `real-estate/plan/CONTENT_INDEX.md` (482 posts)
- `real-estate/plan/LAW_CONTENT_INDEX_AND_AUDIT_2026.md` (204 law-related posts)
- `real-estate/plan/PROPERTY_INDEX.md` (61 properties)

Regenerate that index after every batch upgrade, then update `config/collections.md` with the new counts.

Last updated: 2026-09-08
