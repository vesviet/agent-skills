# Hugo Authority Content Overlay

Content + SEO overlay for the authority blog (English flagship, authority-blog.example.com) and `learn` (Vietnamese twin, learn.authority-blog.example.com) Hugo sites. This overlay is the content/SEO center of gravity for the `hugo-authority-team` pack: it owns the Technical Article Standard 2027, the twin SEO authority model, and the drafting/auditing skills that implement them.

## Included Components

### Rules
- `rules/content-brand.md`: schema completeness, GEO/AEO Answer-First, 1,400+ word depth, Affiliate Compliance, 2026 Information Gain & E-E-A-T, Masterclass Twin publishing model.
- `rules/technical-article-2027.md`: the 7 Technical Content Gates for engineering articles — answer-first, production-grade code (zero pseudo-code, version-pinned), quantitative depth (≥3 verifiable data points / 500 words), Mermaid visualization, Production Failure reality, trade-off framing, verifiable claims.
- `rules/link-topology.md`: Hub-and-Spoke architecture (10 Anchor Pillar Hubs), one-way `learn → authority-blog` authority flow, orphan elimination.
- `rules/seo-authority.md`: twin SEO authority model — canonical/duplication policy (2026-2027 spam rules), AI citation readiness (GEO 2027), entity consistency, on-page technical SEO, per-engine citation KPIs.

### Workflows
- `workflows/content-audit-refresh.md`: 4-sprint remediation for `authority-blog` (Schema Repair, Expansion, Topology, Consolidation).
- `workflows/affiliate-publishing.md`: affiliate/hybrid SEO content production for `learn`.
- `workflows/masterclass-batch-upgrade.md`: deep-research batch upgrades (100 rounds → 20 posts) that produced Batches 1–5.
- `workflows/publish-series.md`: bilingual series production across both sites.
- `workflows/series-sync-upgrade.md`: per-post 100-round deep research and synchronized twin upgrade of a full series (researcher → content-writer → technical-writer → seo-analyst → reviewer pipeline).

### Skills
- `skills/write-hugo-twin-content` (`content-writer`): drafting skill implementing the 2027 gates, twin model, and affiliate trust requirements.
- `skills/audit-technical-article` (`seo-analyst`): per-gate audit of technical articles against `rules/technical-article-2027.md`, emitting `seo-audit-report.json`.

### Config
- `config/sites.md`: site roots, corpus inventory, twin model, cross-site authority rules.

## Corpus Indexes

The overlay consumes — and must stay consistent with — the per-repo content indexes:

- `learn/plan/CONTENT_INDEX.md`
- `authority-blog/reports/CONTENT_INDEX.md`

Regenerate those indexes after every batch upgrade or series change, then update `config/sites.md` with the new counts.

This overlay should be composed with the global core, not copied into the core pack.

Last updated: 2026-09-08
