# Publish Log & AI Visibility Tracking

Conventions for post-publish operational tracking. Once an article is published, the `content-writer` or `seo-analyst` must log it to ensure technical implementation and visibility tracking occurs.

## 1. Publish Log Data Points

For every published article, record:
- **Date Published**
- **Target Keyword & Search Intent**
- **Live URL Slug**
- **Pillar/Cluster Mapping**
- **Internal Links Used** (Source and Target)
- **Gen-AI impressions (first week)** — from Search Console's Generative AI report (worldwide since 2026-08-31); fill in ~7 days after publish

## 2. Schema Implementation Hand-off

- The `seo-analyst` must define the JSON-LD schema requirements (e.g., `Article`, `Review`, `RealEstateListing`, `FAQPage`) in the `seo-metadata.json`.
- The **Frontend Developer** is strictly responsible for implementing this JSON-LD schema into the codebase or CMS template based on the Analyst's spec.

## 3. Weekly AI Visibility Tracking (Rollup)

Traditional SEO tracking (Google Search Console impressions/clicks) is no longer sufficient. 
- **Weekly Task:** The `seo-analyst` must conduct a Weekly Rollup tracking **AI Visibility** across:
  1. **Search Console Generative AI report** (AI Overviews + AI Mode impressions, pages, countries, devices) — first-class KPI alongside classic Performance and Discover
  2. Google AI Overviews / AI Mode citation presence
  3. Perplexity AI Search
  4. ChatGPT / SearchGPT
- **Repeated sampling rule**: LLM brand recommendations are unstable across repeated queries — never conclude cited/not-cited from a single run; log multiple runs across different dates before drawing conclusions
- **Eligibility gate**: verify once that the site is included in "Search generative AI features" in Search Console (an opt-in gate for AI Overviews/AI Mode display)
- **Attribution hygiene**: parse `chatgpt.com` / `perplexity.ai` referrers in analytics; treat third-party AI-rank trackers with skepticism (none have access to Google internal metrics)
- **Feedback Loop:** If visibility is low, adjust `fact density` and `answer-first` structural rules for the next sprint — do NOT resort to information-distorting rewrites (they are now a detection target)

Last updated: 2026-09-01
