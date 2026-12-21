# Information Gain & 3-Tier Decay Triage Playbook

This playbook describes operational protocols for assessing Information Gain (when competitive differentiation is required, using the canonical rubric in `core/skills/content/audit-content/references/information-gain-rubric.md`) and triaging content-health signals across search engines and generative AI surfaces. Thresholds signal human review; they never automatically authorize rewrites, redirects, or decommissioning.

---

## 1. Top 10 SERP Information Gain Differential Protocol

In an era saturated with automated AI paraphrasing, publishing articles that merely restate existing search engine results creates zero brand authority, risks algorithmic de-indexing (Google Helpful Content / Core Updates), and produces zero citations in generative AI engines (Google AI Overviews, ChatGPT Search, Perplexity).

When the brief requires competitive differentiation, assess candidate topics against sampled search results and record scope, evidence and limitations before production begins.

```
       Candidate Topic Proposal
                  │
                  ▼
   [ Sample Current Search/AI Answer Results ]
                  │
                  ▼
      [ Map SERP Consensus Floor ]
(What everyone already says = 0 Value)
                  │
                  ▼
  [ Evaluate 5 Information Gain Vectors ]
   1. Primary Telemetry & Benchmarks
   2. Production Incident & Postmortem Data
   3. Proprietary Architecture & Code
   4. Counter-Consensus Trade-Offs
   5. Interactive Tools & Calculators
                  │
                  ▼
       [ Calculate Non-Commodity Score ]
           /                 \
     Score ≥ 75/100     Score < 75/100
          │                  │
          ▼                  ▼
 [ Commission Brief ]   [ REJECT / REVISE ]
```

### 1.1 The Five Information Gain Vectors

To achieve a passing score, a piece of content must contribute original, uncopied intellectual property across at least one (preferably two) of the following five vectors:

1. **Vector 1: Primary Telemetry & Empirical Benchmarks**:
   - Original hardware measurements, electrical power draws, acoustic measurements, or load-test latency curves.
   - *Production Standard*: Must disclose test methodology, hardware specifications, ambient temperature, sampling duration, and raw tool output (e.g. Hioki 3334 power analyzer, RION NL-52 sound level meter, k6/wrk2 load profiles).

2. **Vector 2: Proprietary Architecture & Production Code**:
   - Concrete configuration files, production diffs, eBPF scripts, or minimal reproducible GitHub repositories.
   - *Production Standard*: Real, executable code solving an edge-case problem that documentation glosses over; zero synthetic pseudo-code.

3. **Vector 3: Counter-Consensus Trade-Off Analysis**:
   - Rigorous, data-backed refutation of widespread industry dogma or vendor marketing claims.
   - *Production Standard*: Demonstrating specifically *where* a popular architectural pattern fails, costs more, or introduces unstated operational burdens (e.g. "Why Microservices Doubled Our AWS Egress Fees and Tripled Latency").

4. **Vector 4: Production Incident & Postmortem Teardowns**:
   - Firsthand accounts of system failures, cascading outage timelines, exact root-cause discoveries, and postmortem remediations.
   - *Production Standard*: Verifiable timelines, exact log extracts, and architectural changes implemented to prevent recurrence.

5. **Vector 5: Interactive Models, Calculators & Tools**:
   - Embedded client-side calculators, sizing simulators, or config file generators.
   - *Production Standard*: Solves a complex mathematical or operational estimation problem directly on the page (e.g. HVAC sizing calculator compliant with TCVN 7830:2021, Kubernetes cluster RAM cost estimator).

---

### 1.2 Non-Commodity Scoring Rubric (0–100)

The canonical 100-point scoring matrix lives in [`../../audit-content/references/information-gain-rubric.md`](../../audit-content/references/information-gain-rubric.md). Bands are mirrored here:

| Score Tier | Evaluation Criteria | Production Decision |
| :--- | :--- | :--- |
| **85–100 (Exceptional)** | Contributes ≥2 original empirical vectors (e.g. raw hardware benchmarks + downloadable production config). Defines the industry benchmark. | **Approved Immediately**; designated as high-priority core pillar asset. |
| **75–84 (Strong)** | Contributes ≥1 verifiable empirical vector (e.g. firsthand incident postmortem or novel trade-off data). Clearly distinct from SERP baseline. | **Approved for Drafting**; satisfies all gateway requirements. |
| **50–74 (Moderate)** | Well-written synthesis, but relies entirely on publicly available documentation without proprietary telemetry or unique operational data. | **REJECTED**; writer must partner with engineering SME to source proprietary proof. |
| **30–49 (Low) / 0–29 (Zero — Commodity Skyscraper)** | Paraphrased regurgitation of top 10 Google search results. Zero information gain; pure search engine spam. | **REJECTED PERMANENTLY**; brief cancelled. |

---

## 2. The 3-Tier Content Decay Triage Framework

Content is a depreciating asset. Code samples become outdated, search algorithms shift, and generative AI engines continually recalibrate citation sources. Content Managers must audit portfolio inventory across three distinct decay vectors:

```
+---------------------------------------------------------------------------------------+
| 3-TIER CONTENT DECAY VECTORS & ACTION MATRIX                                          |
+---------------------------------------------------------------------------------------+
| [Tier 1: Algorithmic SERP Decay] ====> >3 rank drop or >25% MoM organic traffic drop  |
| [Tier 2: Generative Citation]    ====> ≥15% citation drop in AI engines over 30 days  |
| [Tier 3: Factual & Temporal]     ====> >18-month stats, deprecated APIs, broken links |
+---------------------------------------------------------------------------------------+
```

### 2.1 Tier 1: Algorithmic SERP Decay
- **Diagnostic Triggers**:
  - Primary target keyword drops >3 positions on Google SERP over a 30-day moving window.
  - Organic clicks/impressions in Google Search Console decline >25% Month-over-Month (MoM) without seasonal explanation.
- **Root Causes**:
  - Search intent shift (e.g. query moved from conceptual definition to software tool comparison).
  - Competitor published a superior asset scoring higher on Information Gain.
  - SERP feature displacement (Google AI Overviews or Video Packs occupying organic real estate above the fold).
- **Review Action (default target: 30 days)**: scoped rewrite/expansion brief through editorial review; record evidence, scope and applicable Information Gain assessment.

---

### 2.2 Tier 2: Generative Engine / GEO Citation Decay
- **Diagnostic Triggers**:
  - Citation frequency drops ≥15% across Google AI Overviews, ChatGPT Search, and Perplexity over a 30-day tracking window.
  - Brand or domain disappears from generative comparison queries ("Best edge database for Astro").
- **Root Causes**:
  - Missing atomic BLUF answer block (≤60 words) at section openings, preventing LLM passage extraction.
  - Low factual density (<3 verifiable data points per 500 words).
  - Missing Schema.org entity markup (`about` and `mentions` Wikidata tags).
  - Lack of markdown comparison tables (LLMs heavily weight structured tabular data for synthesis).
- **Review Action (default target: 30 days)**: assess applicable answer blocks, structured tables and entity markup against current site policy; implement through editorial review.

---

### 2.3 Tier 3: Factual & Temporal Decay
- **Diagnostic Triggers**:
  - Content references framework or library versions that are deprecated or unsupported.
  - Sourced statistics or industry survey figures are >18 months old.
  - Automated link crawler detects HTTP 404/410 non-200 outbound links.
- **Root Causes**:
  - Natural software obsolescence; platform breaking changes; expired research links.
- **Review Action (default target: 15 days)**: verify code snippets against current LTS runtime, refresh data points and repair broken hyperlinks.

---

## 3. Triage Action Types, Review Targets & Lifecycle Proposals

Use health signals to prioritize human review. Response targets below are configurable defaults; a target governs when the decision happens, not an automatic content change. Redirects, consolidation, decommissioning and removal require evidence, owner/policy approval, a recovery/rollback plan, and authorized implementation.

| Action | Typical trigger/condition | Scope of work | Default review target |
| :--- | :--- | :--- | :--- |
| Quick patch | Verified factual staleness, broken links, minor version drift | Update facts, refresh data, fix links | ≤15 days from triage |
| Structural rewrite | Sustained search/citation decline on a high-value asset with documented evidence | Scoped brief, restructured draft through editorial review | ≤30 days from triage |
| Consolidation (redirect) | Cannibalization evidence and URL map; traffic/backlink impact assessed | Merge strongest content; propose 301 with recovery plan | ≤20 days from triage |
| Decommission (410) | Obsolescence/obligations evidence and replacement review | Propose removal; record approval and rollback/restore plan | ≤10 days from triage |

### 3.1 ROT Review Methodology (Redundant, Outdated, Trivial)

Flag candidates for human review; do not automatically delete:

- **Redundant (Cannibalizing)**: URLs targeting identical intents with overlapping titles. Propose merging into the strongest URL via a mapped redirect with impact evidence.
- **Outdated (Beyond Economical Repair)**: Content covering abandoned technologies or retired product lines. If it holds backlinks, propose a redirect to the closest thematic pillar; otherwise record decommissioning as a proposal.
- **Trivial (Low Value / Zero Engagement)**: Thin posts with negligible engagement over a documented window. Record the evidence; route decommissioning through owner approval and a recovery plan.

