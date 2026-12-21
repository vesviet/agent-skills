## Content Writer Review Checklist

This reference checklist provides comprehensive, actionable criteria for evaluating long-form editorial articles, direct-response conversion copy, landing pages, and multi-channel derivative assets.

### 1. Editorial Drafting & Narrative Standards
- **BLUF Answer-First Execution**: The opening block immediately under each H2 heading provides a concise, direct answer (≤30 words) followed by quantified metric proof (≤30 words, total ≤60 words) prior to narrative expansion.
- **Fact Density Benchmark**: Narrative sections maintain a minimum of 3 verifiable, concrete data points (measurements, versions, benchmark numbers, sourced statistics) per 500 words.
- **Logical Query Hierarchy**: H2 headings map cleanly to primary user query intents; H3 subheadings isolate and resolve discrete query fan-out sub-questions.
- **Structural Scanability**: Complex configurations, comparative metrics, and multi-step procedures use structured Markdown comparison tables, numbered sequences, or tight bulleted modules instead of walls of unbroken text.
- **Entity Salience & Clarity**: Primary domain entities (Wikidata QIDs, exact architectural component names, protocol standards) are introduced early, disambiguated, and used consistently throughout.

### 2. Direct-Response Copywriting Frameworks
- **Framework Intent Fit**: Copy cleanly adopts a direct-response framework matched to prospect awareness stage:
  - *AIDA (Attention, Interest, Desire, Action)*: For cold/unaware audiences seeking comprehensive transformation.
  - *PAS (Problem, Agitation, Solution)*: For problem-aware audiences requiring acute pain identification and relief.
  - *BAB (Before, After, Bridge)*: For aspirational audiences demonstrating the current friction vs. ideal future state.
  - *FAB (Features, Advantages, Benefits)*: For feature announcements translating technical specs into business advantages.
  - *Hook-Story-Offer*: For narrative landing pages and executive emails building trust before presenting commercial value.
- **Value Proposition Clarity**: The core value proposition is distinct, quantified, and immediately discernible within the hero section (above the fold) without ambiguous buzzwords.
- **Objection Handling**: Common friction points (implementation complexity, pricing transparency, security compliance, data ownership, switching costs) are proactively raised and neutralized.
- **Friction-Free CTAs**: Calls-to-action utilize unambiguous action verbs, state immediate next steps, eliminate micro-friction ("No credit card required", "Deploy in 3 minutes"), and avoid generic "Click here" or "Submit".

### 3. Behavioral Marketing Psychology & Ethical Persuasion
- **Authentic Social Proof**: Customer testimonials, adoption statistics, case study metrics, and client logos reflect verified users; zero simulated quotes, invented testimonials, or inflated customer counts.
- **Legitimate Authority**: Trust cues reference genuine practitioner credentials, published research, independent audit certifications, or open-source repo telemetry.
- **Verifiable Scarcity & Urgency**: Deadlines, inventory counts, and cohort caps correspond to actual physical, operational, or scheduling limitations; zero synthetic countdown timers, fake "only 2 seats remaining" banners, or deceptive exit modals.
- **Radical Risk Reversal**: Guarantees, trial terms, cancellation policies, and rollback paths are explicitly defined in plain English with zero hidden lock-in clauses.
- **Ethical Reciprocity & Loss Aversion**: Substantive value (actionable checklists, calculators, templates) is delivered before any commercial request; loss aversion highlights genuine risks of inaction (e.g. security vulnerabilities, maintenance overhead) without fear-mongering or shame framing ("No, I don't want to grow").

### 4. Contextual Style Review
- **Cliché Review Prompts**: use the canonical reference's example list as review prompts; retain quoted, required or accurate terminology, and record justified uses.
- **Cadence Review**: check sentence variation where the format benefits; 20/60/20 and numeric cadence scores are diagnostics, not authorship or publication tests.
- **Anti-Monotony Review**: address repetitive sentence rhythm where it hurts readability; do not enforce a rigid three-sentence cutoff.
- **Active Voice Review**: prefer explicit agency when it improves accountability; an ≥85% target is a diagnostic requiring stated measurement method, with passive voice allowed when clearer.
- **Boilerplate Review**: assess whether openers, transitions and summaries genuinely orient the reader; rewrite only when they add no value.

### 5. Evidence & E-E-A-T Authenticity
- **Evidence Appropriate To Claims**: match evidence type and depth to each material claim and its risk; primary data, execution artifacts, case evidence and provenance-labeled media are evidence types, not a mandatory quota.
- **Zero Fabricated Evidence**: all material claims trace to reproducible evidence or authorized sources; hypothetical data is labeled and unavailable proof recorded as a gap.

### 6. Information Gain (when required by brief)
- **Canonical Rubric**: apply `core/skills/content/audit-content/references/information-gain-rubric.md` only when competitive differentiation is in scope; record score, rubric version, query/scope and evidence.
- **Substantive Differentiation**: document the meaningful delta and its evidence when required; there is no universal minimum asset count.
- **No Misrepresentation**: never label a qualitative rating as a numeric score, and never promise rankings or AI citations from a score.

### 7. Omnichannel Repurposing & Semantic Drift Prevention
- **Preservation of Technical Invariants**: Derivative assets (LinkedIn posts, X/Twitter threads, newsletters, short video scripts) preserve material architectural trade-offs, security warnings, prerequisite dependencies, and failure modes appropriate to the channel.
- **Entity & Version Fidelity**: Exact version numbers, configuration flags, and performance figures remain identical between parent articles and short-form snippets.
- **Channel-Native Structuring**: Variants respect native platform formats (hook + value + discussion prompt for LinkedIn, threaded tension + proof + CTA for X) without copying and pasting raw article excerpts.

### 8. Technical & Format Hygiene
- **Frontmatter Schema Compliance**: Target CMS frontmatter (Astro MDX, Hugo YAML) validates against the active site schema, including required slug/author/canonical/tag fields where the site requires them.
- **Machine Contract Emission**: `contracts/schemas/content-handoff.json` records lifecycle status, claim/source evidence, applicable reviews and rights; style diagnostics are optional evidence, not gates.
- **Media Asset Provenance**: Media includes descriptive alt text (80–125 characters) and appropriate source/rights/consent records; C2PA applies where required by policy for provenance.
