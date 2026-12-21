# Content Writer Anti-AI Standards & Editorial Discipline

This reference defines editorial guidance for Content Writer. Cadence and active-voice measures are review diagnostics, not standalone proxies for factual accuracy, quality, or human authorship. Apply wording checks to authored prose; exclude quotations, source titles, code, and required technical terms, and document justified exceptions.

---

## 1. Style Patterns & Replacement Suggestions

The following terms and patterns are editorial review prompts, not evidence of AI authorship or factual quality. Review authored prose for clarity, precision and audience fit; allow quotations, titles, technical terminology and justified uses. Automated matches prompt contextual review, not automatic failure.

| Word / Phrase | Possible Concern | Editorial Alternative |
| :--- | :--- | :--- |
| **delve / delve into** | Generic transition | inspect, analyze, test, examine |
| **tapestry / rich tapestry** | Abstract metaphor | architecture, system, sequence |
| **testament / testament to** | Inflated emphasis | shows, demonstrates, confirms |
| **unlock / unlock the power** | Promotional hype | configure, enable, use |
| **game-changer** | Overstatement | describe the specific change or trade-off |
| **beacon / beacon of** | Dramatic filler | name the concrete model or standard |
| **pinnacle / pinnacle of** | Unsupported superlative | provide a supported comparative description |
| **foster / foster innovation** | Vague verb | build, generate, produce |
| **realm / in the realm of** | Throat-clearing | in, across, for |
| **crucial / vital / paramount** | Unsubstantiated urgency | required, prerequisite, or state the actual importance |
| **harness / harness the power** | Generic tech filler | run, use, query |
| **navigating / navigating the** | Unclear framing | evaluate, migrate, choose |
| **intertwined / interlinked** | Abstract relation | depends on, triggers, blocks |
| **multifaceted** | Unspecified complexity | name the distinct parts |
| **underpin / underpins** | Abstract structure | supports, enforces, operates beneath |
| **cornerstone** | Metaphorical filler | primary dependency or prerequisite |
| **elevate / elevate your** | Promotional vagueness | improve, refine, or specify the result |
| **shed light / shed light on** | Unnecessary flourish | clarify, explain, measure |
| **ever-evolving** | Empty temporal claim | state what changed and when |
| **dive deep / deep dive** | Colloquial filler | teardown, audit, or trace |
| **at the forefront** | Unsupported leadership claim | document adoption or deployment evidence |
| **spearhead** | Corporate jargon | led, created, initiated |
| **seamless / seamlessly** | Absolute friction claim | specify the actual integration behavior |
| **robust / robustness** | Vague reliability claim | name tested tolerances or failure behavior |
| **groundbreaking / revolutionary** | Inflated novelty claim | substantiate the novelty or describe it precisely |
| **cutting-edge** | Quickly dated label | state the version, date or maturity |
| **a holistic approach** | Unspecified scope | state the components and boundaries |
| **leverage / utilize / facilitate** | Corporate or weak agency | use, apply, automate, route where accurate |


### 1.2 Editorial Patterns to Review

The examples below illustrate generic patterns that often weaken copy; they are prompts for editorial judgment, not prohibited strings. Retain wording when it is quoted, required, accurate, or clearer for the audience. Rewrite only when a pattern is vague, repetitive, misleading, or unsupported.

1. Broad context openers may delay the actual answer; prefer the specific question, finding, or constraint when that improves the piece.
2. Transition fillers may repeat the preceding section; keep transitions that genuinely orient the reader.
3. Conclusion summaries may add little; prefer an actionable takeaway when useful, but do not force a CTA into informational work.
4. Hedges should accurately reflect uncertainty; remove empty hedging, but retain calibrated uncertainty and boundary conditions.

---

## 2. Quantitative Burstiness & Natural Perplexity Standards

Robotic text is marked by flat, uniform sentence lengths (typically hovering between 15 and 20 words) and monotonic clause cadences. Human engineering prose exhibits high *burstiness* (sharp variance in sentence lengths) and natural *perplexity* (precise, domain-grounded vocabulary rather than high-probability generic tokens).

### 2.1 Sentence Cadence Diagnostic

Use the 20/60/20 distribution as an editorial diagnostic for prose where varied cadence fits the format: short 3–7 words, medium 8–18 words, complex 19–28 words. Do not force the distribution in headlines, tables, code, quotations, legal copy, UI text, or short-form formats. Sentence-length statistics do not prove human authorship or content quality.

```
┌────────────────────────────────────────────────────────────────────────┐
│                        20/60/20 CADENCE TARGETS                        │
├───────────────────┬────────────────────────────────┬───────────────────┤
│ Short Sentences   │ Medium Sentences               │ Complex Sentences │
│ (~20% of total)   │ (~60% of total)                │ (~20% of total)   │
│ 3 to 7 words      │ 8 to 18 words                  │ 19 to 28 words    │
│ Impact & Rhythm   │ Core Technical Narrative       │ Nuanced Trade-offs│
└───────────────────┴────────────────────────────────┴───────────────────┘
```

### 2.2 Cadence Review Questions

- Vary sentence openings when repetition distracts from meaning.
- Avoid repeated sentence lengths where it makes prose monotonous; do not enforce a rigid three-sentence cutoff.
- Keep domain-exact terminology, but prefer clarity over substitutions made only to avoid a word list.

### 2.3 Natural Perplexity Heuristic

- Replace generic verbs with domain-exact verbs when that improves precision; prefer clarity over substitutions made only to avoid a word list.
- Avoid unnecessarily abstract phrasing when a standard industry term is clearer; do not distort terminology for “natural perplexity.”

---

## 3. Active Voice & Subject Agency Playbook

Passive voice obscures technical accountability and dilutes reader confidence. In software architecture and engineering documentation, readers need to know exactly *who* or *what* executes an action.

### 3.1 Active Voice Review

Prefer explicit agency when it improves accountability. An ≥85% target may be used as a diagnostic for narrative prose when the language and measurement method support it; automated counts are estimates. Record sampling/method and limitations when reporting a percentage, and allow passive voice when clearer, accurate, or the actor is unknown/irrelevant.

### 3.2 Strict Subject Agency

Use explicit subject agency when it improves accountability; passive construction is acceptable when it is clearer or more accurate, particularly when the actor is unknown or irrelevant.
- *Weak / Passive:* "A 40% reduction in memory overhead was observed when compression was enabled."
- *Active / Agentic:* "Enabling zstd compression slashed worker memory overhead by 40%."
- *Weak / Agentless:* "Configurations should be updated before deployments are initiated."
- *Active / Agentic:* "DevOps engineers must update the Helm values file before initiating the Canary deployment."

### 3.3 Active Voice Transformation Table

| Passive / Evasive Construction | Active / Agentic Transformation | Mechanical Improvement |
| :--- | :--- | :--- |
| "It was decided that PostgreSQL would be adopted." | "The team selected PostgreSQL to handle relational consistency." | Names the decision-maker and operational rationale. |
| "Errors are caught and handled by the middleware." | "The middleware catches unhandled panics and returns HTTP 500." | Specifies exact error state and concrete HTTP response. |
| "Performance improvements can be achieved through caching." | "Redis caching cuts database query latency from 85ms to 4ms." | Replaces vague potential with verified metric proof. |
| "Logs should be reviewed when latency spikes occur." | "Inspect Grafana tail logs the moment p99 latency exceeds 200ms." | Replaces passive suggestion with imperative operational threshold. |

---

## 4. Evidence, Experience & Media Provenance

This section distinguishes (a) evidence that supports factual claims, (b) firsthand experience signals, and (c) media provenance. Do not substitute a C2PA credential, screenshot, or code sample for evidence of an unrelated claim. For technical/evaluative articles, aim for two distinct applicable evidence types; for other formats/topics, use sources appropriate to the claims and record unavailable proof without inventing it.

### 4.1 Evidence types (not interchangeable)

```
┌────────────────────────────────────────────────────────────────────────┐
│                   APPLICABLE EVIDENCE TYPES (NOT A QUOTA)                │
├────────────────────┬────────────────────┬──────────────────────────────┤
│ 1. Primary Data    │ 2. System Logs     │ 3. Production Case Study     │
│ Telemetry & Stats  │ Traces & Repros    │ Real Architectural Trade-off │
├────────────────────┴────────────────────┴──────────────────────────────┤
│ 4. Visual Proof with C2PA Provenance Metadata                          │
│ Architecture Diagrams, Verified Screenshots, Execution Flamegraphs     │
└────────────────────────────────────────────────────────────────────────┘
```

1. **Primary Data with Timestamped Sources:** Cite source, verification date, and test environment when reporting metrics.
2. **Execution Artifacts:** Use logs, traces, diffs, or reproducible examples to support claims they actually demonstrate.
3. **Production Case Studies:** Attribute first-hand deployment, incidents, and trade-offs to an authorized source; redact confidential details.
4. **Media Provenance:** Record source and rights/consent context for visuals; C2PA credentials describe media provenance, not the truth of article claims.

---

## 5. Research Depth & Source Verification

Use an appropriate research depth for the brief, claim risk and source material. Four passes are a useful in-line workflow for novel or contested technical claims, but are not mandatory when a verified Researcher report or supplied-source brief already covers the claims. Researcher synthesis must include traceable sources and unresolved gaps.

| Pass | Focus | Deliverables & Verification |
| :--- | :--- | :--- |
| **Pass 1: Architecture & Intent Mapping** | Map user search intent, query fan-out sub-questions, and competitor SERP landscape. | Structured outline with H2/H3 hierarchy; intent classification; identified SERP gaps. |
| **Pass 2: Evidence & Asset Gathering** | Gather sources and evidence appropriate to the claims and risk. | Claim-to-source notes; record any unavailable proof or SME review need. |
| **Pass 3: Answer-First Drafting** | Apply BLUF requirements from the brief; keep claims tied to evidence. | Draft body and query coverage; note when a requested metric proof is unavailable. |
| **Pass 4: Editorial Review & Handoff** | Review for clarity, evidence, voice, and applicable quality gates. | Record diagnostic results, exceptions, open claims, and handoff status. |

---

## 6. Anti-Slop Self-Scan Procedure & Verification Gates

Before submitting publishable work or a requested handoff, review the applicable items and record evidence and exceptions. A mechanical check prompts review; it does not automatically determine authorship, factual accuracy, or publication eligibility.

1. **The Isolation Test:** Read each section independently outside the context of the article. Ask: *"Could this paragraph appear unchanged on a competitor's blog or a generic AI summary?"* If yes, it is boilerplate. Rewrite with specific codebase, product, or benchmark details.
2. **Cliché review:** search for listed patterns in authored prose and review context; exclude quotes, code, titles, and required terminology.
3. **Voice review:** use a repeatable sampling method where an active-voice percentage is requested; report method and uncertainty.
4. **Cadence review:** inspect sentence variation where suitable for the format; do not optimize solely for a numeric distribution.
5. **Evidence review:** verify material claims against cited sources; separate claim support, experience signals, and media rights/provenance.
6. **Handoff Documentation:** Record applicable review results, evidence gaps and exceptions in `content-handoff.json`; omit diagnostics that are not meaningful for the format.

---

Last updated: 2026-12-19
