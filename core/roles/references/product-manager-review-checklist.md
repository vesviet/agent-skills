## Product Manager Review Checklist

This reference checklist provides operational product discovery, outcome governance, AI feature specification, and unit economics criteria for product management to meet SOTA 2026–2027 standards. It establishes non-negotiable verification gates across North Star Metric alignment, hypothesis-driven validation, 4-Pillar Agent ROI modeling, Cost-per-Verified-Outcome ($CPVO$), Human-in-the-Loop (HITL) governance, probabilistic acceptance criteria, golden eval datasets, EU AI Act Article 50 compliance, and agentic drift controls.

### 1. Outcome-Driven Strategy & North Star Metric Alignment (`VANITY-METRIC LOCK`)
- **Measurable Value Delivery**:
  - every product brief traces directly to a measurable impact on the North Star Metric (NSM) or specific user journey stage (Acquisition $\rightarrow$ Activation $\rightarrow$ Retention $\rightarrow$ Expansion)
  - vanity metrics ("total AI query volume", "number of features shipped", unverified "time saved") rejected in favor of behavioral outcomes and retention impact
- **Problem-First Framing & Non-Goals**:
  - briefs define the fundamental user problem and underlying business opportunity before specifying solution features; explicit non-goals documented to prevent scope bloat
  - user persona journey maps document concrete friction points, cognitive load metrics, and baseline completion times before feature intervention
  - competitive baseline comparisons articulate why an agentic solution outperforms deterministic or static API alternatives

### 2. Hypothesis-Driven Discovery & Kill-Early Discipline (`HYPOTHESIS LOCK` / `KILL-EARLY LOCK`)
- **Structured Testable Hypotheses**:
  - significant product initiatives framed using the canonical hypothesis template:
    > *"Given [validated insight], changing [X] will result in [measurable outcome] for [user segment]."*
  - validation type selected and executed before committing engineering capacity: Problem Validation, Solution Validation, Demand Validation, or Pricing Validation
- **Kill-Early Protocol & Pivot Criteria**:
  - explicit kill criteria and negative signal thresholds defined prior to discovery spikes; negative validation signals trigger immediate pivot or retirement, preventing sunk-cost traps
  - customer discovery interviews ($\ge 5$ target domain users) transcribed, synthesized, and linked in `contracts/schemas/assumptions-ledger.json` and `contracts/schemas/solution-brief.json`

### 3. 4-Pillar Agent ROI Framework (`AGENT-ROI-4PILLAR-LOCK`)
- **Mathematical Multi-Pillar Value Formulation**:
  - every autonomous agent or AI capability proposal must quantify ROI across the 4 canonical enterprise pillars:
    $$ROI_{\text{Agent}} = \frac{(\Delta \text{Labor Savings} + \Delta \text{Speed Value} + \Delta \text{Error Reduction} + \Delta \text{New Revenue}) - C_{\text{Agent Infra}}}{C_{\text{Agent Infra}}} \times 100\%$$
    1. **Labor Displacement/Augmentation**: reduction in human engineer or specialist hours ($H_{\text{saved}} \times \text{Hourly Rate}$)
    2. **Process Cycle Time Compression**: value generated from shipping hours/days earlier ($\Delta t_{\text{cycle}} \times \text{Opportunity Rate}$)
    3. **Error Remediation Savings**: reduction in production incidents and regression fix costs ($\Delta N_{\text{bugs}} \times \text{Avg Remediation Cost}$)
    4. **New Revenue Capacity**: incremental throughput enabled by 24/7 autonomous operations ($\Delta Q_{\text{throughput}} \times \text{Unit Margin}$)
  - proposals showing negative or unverified 4-pillar returns rejected prior to engineering allocation

### 4. Cost-per-Verified-Outcome ($CPVO$) & Token Unit Economics (`UNIT-ECONOMICS LOCK`)
- **Comprehensive Outcome Cost Accounting**:
  - product financial models must compute **Cost-per-Verified-Outcome** ($CPVO$) rather than naive raw token inference costs:
    $$CPVO = \frac{\sum (C_{\text{inference}} + C_{\text{eval}} + C_{\text{guardrails}} + C_{\text{HITL Review}})}{N_{\text{verified successful outcomes}}}$$
  - target $CPVO$ must maintain a minimum $60\%$ gross margin buffer against the customer willingness-to-pay baseline
- **PromQL Operational Telemetry**:
  ```promql
  # Real-time Cost-per-Verified-Outcome calculation
  sum(rate(ai_inference_cost_usd_total[1h]) + rate(human_review_cost_usd_total[1h])) 
  / (sum(rate(ai_verified_outcomes_total[1h])) > 0 or vector(1))
  ```

### 5. Blast Radius Classification & Mandatory HITL Governance (`HITL LOCK` / `BLAST-RADIUS-TIER-LOCK`)
- **4-Tier Autonomous Blast Radius Modeling**:
  | Tier | Classification | Blast Radius Impact | Operating Mode | Approval Requirement |
  | :--- | :--- | :--- | :--- | :--- |
  | **Tier 1** | Suggestion / Read-Only | Zero systemic risk | Autonomous draft | None (passive user review) |
  | **Tier 2** | Localized Workspace Mutation | Contained within user session | Autonomous execution | Reversible via single-click undo |
  | **Tier 3** | Shared System Mutation | Affects team configuration or DB schema | Pauses execution | Technical Lead explicit approval |
  | **Tier 4** | Irreversible / Financial | Production deployments, money movement | Blocked fail-closed | Cryptographic dual sign-off |
- **High-Stakes Domain Prohibition**:
  - fully autonomous execution in high-stakes domains (financial transactions, employment/hiring decisions, medical/legal advice) is strictly prohibited

### 6. Probabilistic Acceptance Criteria & Quality Envelopes (`PROBABILISTIC-ACCEPTANCE LOCK`)
- **Statistical Quality Targets & Hallucination Ceilings (risk-scoped defaults)**:
  - every generative AI feature defines probabilistic acceptance envelopes with a stated measurement method, sample/window and confidence approach; thresholds are approved per use case and risk tier, not universal constants
  - baseline starting points (revise with evidence and record the rationale): precision/recall targets calibrated to the use case, a hallucination ceiling where unsupported claims carry user/business impact, and P95 latency envelopes with graceful degradation fallbacks
  - any significance claim ($p$-value) must state the test, power, sample method and applicability; do not inherit a default alpha without a designed test
- **Continuous Evaluation Harness Configuration**:
  ```yaml
  # promptfoo evaluation configuration gate
  prompts: [prompts/system-v2.txt]
  providers: [anthropic:claude-sonnet-4-6]
  tests: evals/golden/feature-cases.yaml
  assert:
    - type: latency
      threshold: 3000
    - type: llm-rubric
      value: "Does not invent fake policy numbers or hallucinate non-existent features"
      threshold: 0.95
  ```

### 7. Golden Evaluation Datasets & Benchmark Curation (`EVAL-DATASET LOCK`)
- **Git-Versioned Benchmark Repositories**:
  - before promoting prompt/model changes with material user impact, curate and version a Golden Evaluation dataset covering edge cases, adversarial prompts, and diverse domain inputs; size and composition follow the feature's risk tier and are recorded with rationale (a fixed case count is an example default)
  - automated CI/CD eval gates block prompt or model migrations when the agreed regression tolerance is exceeded; record the configured tolerance

### 8. EU AI Act Article 50 & Transparency Compliance (`ARTICLE-50 TRANSPARENCY LOCK`)
- **Disclosure, Marking & Provenance (separate applicability decisions)**:
  - conversational AI: specify prominent user-facing interaction disclosure where the user interacts with AI and the obligation applies
  - AI-generated content: specify machine-readable marking (`data-ai-generated`) where content-type/platform applicability requires it
  - synthetic media: specify C2PA Content Credentials/provenance where media is generated or materially altered
  - each item is classified applicable/not applicable with jurisdiction, platform and date evidence; legal uncertainty escalates to counsel

### 9. Agentic PRD Goal & Constraint Envelopes vs Static Task Lists
- **Goal-Oriented Specification Structure**:
  - PRDs for agentic features specify Goal & Constraint Envelopes rather than rigid procedural steps:
    ```json
    {
      "feature_id": "auto-reconciliation-v2",
      "target_objective": "Reconcile daily payment gateway settlements against internal ledger",
      "constraints": {
        "max_discrepancy_cents": 0,
        "max_runtime_minutes": 15,
        "blast_radius_tier": 3,
        "hitl_approval_required_above_cents": 50000
      },
      "evaluation_dataset_ref": "evals/golden/payment-reconciliation-v2.json"
    }
    ```

### 10. Continuous 4-Risk Discovery & Evaluation-Driven Development (EDD)
- **SVPG 4-Risk Evidence Gate**:
  - Value, Usability, Feasibility, and Viability risks are explicitly evaluated via Build-to-Learn prototypes and model interviews prior to build commitment (`python3 core/skills/product/conduct-product-discovery/scripts/score_assumptions.py`)
  - any unvalidated assumption with $\text{Risk Score} = \text{Impact} \times (6 - \text{Confidence}) \ge 15$ blocks downstream Sprint Backlog intake
- **Evaluation-Driven Development (EDD) 4-Pillar Rubric**:
  - **Domain-Specific Capability**: niche domain policy/terminology accuracy verified against Golden Dataset
  - **Generation Quality**: factual grounding, coherence, and tone scored above target percentile
  - **Instruction-Following**: JSON schema conformance, format locks, and refusal precision verified
  - **Cost, Latency & Guardrails**: token overhead, TTFT/p95 latency, and $CPVO$ inside gross margin envelope

### 11. Gate Review & Contract Conformance Verification Table
| Verification Gate | Target Invariant | Required Tool / Command | Pass Criteria |
| :--- | :--- | :--- | :--- |
| **4-Risk Discovery Gate** | Unvalidated risks $< 15$ (default threshold) | `python3 core/skills/product/conduct-product-discovery/scripts/score_assumptions.py --input <ledger-or-pack>.json` | 0 blocking high-risk assumptions |
| **4-Pillar ROI Margin** | ROI target set per initiative | Financial modeling review | All applicable pillars quantified; assumptions recorded |
| **CPVO Unit Margin** | Margin target set per pricing model | Billing & token telemetry audit | $CPVO$ within approved envelope |
| **Golden Eval Dataset** | Risk-scoped coverage, Git-versioned | `ls evals/golden/*.json` (project-local path; example) | Dataset ref + version recorded; tolerance agreed |
| **Hallucination Ceiling**| Approved per-risk ceiling | `promptfoo eval -c <config>` (when configured) | Within approved ceiling on the agreed sample |
| **EU Article 50 Gate**  | Applicability classified per obligation | DOM inspect / `c2patool inspect` when applicable | Disclosure/marking/provenance state matches classification |
| **Brief & Ticket Schema** | Valid `solution-brief.json` & `feature-ticket.json` when used | `python3 core/scripts/validate-contracts.py` | 100% schema compliant |
| **HITL Tier Boundaries** | Blast radius within approved autonomy tier | Security policy review | Tiers requiring approval have recorded approval |
| **Kill Criteria Defined**| Clear pivot metric set | Product brief sign-off | Documented quantitative kill signal |
