## Product Owner Review Checklist

This reference checklist establishes SOTA 2026–2027 operational verification gates for AI-Native Product Ownership: Scrum Product Goal and Sprint Goal coherence, DEEP backlog hygiene, 10-point Definition of Ready (DoR) and Definition of Done (DoD) enforcement, SPIDR vertical slicing, Evals Triad probabilistic acceptance, graceful degradation, prompt/context debt governance, and empirical Sprint Review value acceptance.

### 1. Product Goal & Sprint Goal Coherence (`PRODUCT-GOAL-LOCK` / `SPRINT-GOAL-LOCK`)
- **Unbroken Goal Lineage**:
  - [ ] active Sprint Goal articulates a singular measurable user or business outcome (not "finish 14 tickets")
  - [ ] every committed Sprint Backlog item traces directly to the active Sprint Goal or explicit operational resilience allocation (default hygiene share 30%, overridable with recorded rationale)
  - [ ] sprint commitment predictability ratio remains healthy across rolling sprints:
    $$\text{Predictability} = \frac{\text{Committed Value Slices Accepted}}{\text{Total Value Slices Committed}} \ge 0.80$$
- **Scope Integrity**:
  - [ ] explicit Sprint Non-Goals listed to shield developers and autonomous coding agents from stakeholder distractions
  - [ ] any urgent mid-sprint insertion (`NO-MID-SPRINT-SCOPE-INJECTION-LOCK`) explicitly swaps out equal or greater effort

### 2. DEEP Backlog Hygiene & Economic Ordering
- **DEEP Compliance Check**:
  - [ ] **D**etailed appropriately: top 1–2 sprints carry complete BDD AC and `feature-ticket.json` payloads; lower horizons stay coarse themes
  - [ ] **E**stimated: top backlog items carry cross-functional effort sizing validated by Technical Lead / Engineers
  - [ ] **E**mergent: backlog ordering updates after every Sprint Review, telemetry anomaly, or assumption test
  - [ ] **P**rioritized: top horizon ordered strictly by economic flow ($\text{WSJF} = \frac{\text{Cost of Delay}}{\text{Job Size}}$), not HiPPO rank
- **Flow Efficiency Guardrail**:
  - [ ] active wait states vs touch time monitored to prevent bottlenecked refinement queues:
    $$\text{Flow Efficiency} = \frac{T_{\text{active work}}}{T_{\text{total cycle}}} \times 100\%$$

### 3. 10-Point Definition of Ready (DoR) Gate (`DOR-GATE-LOCK`)
Verify 10/10 criteria before any item enters active sprint capacity:
1. [ ] Clear actor, user goal, and business outcome (`As a <role>, I want <capability>, so that <measurable value>`)
2. [ ] Traceable to an active Product Goal and NSM/journey metric
3. [ ] Explicit **Preserved Behavior** vs **Changed Behavior** boundaries documented
4. [ ] Atomic BDD Given/When/Then acceptance criteria obeying the Single-Action Invariant (`When` has 1 action verb; bounded heuristic allows valid "and" conjunctions and rejects explicit action chains)
5. [ ] Explicit **Negative & Exception Cases** with system state / failure guarantees defined
6. [ ] Vertically sliced end-to-end (`VERTICAL-SLICE-LOCK`) — deliverable and testable independently
7. [ ] External dependencies, contracts, and test data prerequisites resolved or explicitly stubbed
8. [ ] Bounded effort (default slice cap $\le 3$ engineering days; risk-scoped override recorded with rationale)
9. [ ] Security, privacy, and compliance triggers assessed (`data-classification.yaml`, GDPR legal basis if PII present)
10. [ ] For AI stories: Golden Eval dataset reference, statistical thresholds, HITL trigger, and graceful degradation behavior specified (non-AI tickets report this criterion as not applicable, never silently skipped)

**Machine screen scope**: `audit_backlog_readiness.py` validates all 10 criteria against the canonical `feature-ticket.json` shape (adapter fields documented in the script header) and the legacy backlog-pack shape. It is a deterministic structural screen: DoR 4 uses the bounded Single-Action heuristic, and DoR 2/8/9/10 pass only when the required references and fields are present. Threshold adequacy, evidence quality, and SME judgment still require manual review plus the CI evidence gates below.

### 4. 10-Point Definition of Done (DoD) Enforcement (`DOD-ENFORCEMENT-LOCK`)
Verify 10/10 criteria at Sprint Review; zero waivers allowed for schedule optics:
1. [ ] Automated unit, integration, and contract tests passing 100% (exit code 0) in CI
2. [ ] AI/agentic core logic satisfies mutation testing score baseline ($\ge 75\%$ mutants killed)
3. [ ] Linting, formatting, static analysis, and build checks pass with zero blocking warnings
4. [ ] Security scan and OWASP ASI/AST10 checks pass; zero leaked credentials or unsafe egress
5. [ ] Preserved behavior regression suite verified clean (zero silent regressions)
6. [ ] Production observability telemetry emitted (latency p95/p99, error counters, structured logs)
7. [ ] For AI features: CI Evals Triad passed against Golden Dataset within the approved regression tolerance (default example: no $> 2.0\%$ drop; record the configured tolerance)
8. [ ] For AI features: EU AI Act Article 50 user disclosure and C2PA provenance verified when applicable
9. [ ] User-facing documentation / release notes delta captured or updated
10. [ ] Deployed cleanly to verification/staging environment ready for stakeholder/PO inspection

### 5. SPIDR Vertical Story Slicing Playbook
- **Five Canonical Slicing Axes**:
  - [ ] **S — Spike**: separate unknown technical/AI feasibility probe (time-boxed learning output) from build execution
  - [ ] **P — Paths**: slice multi-branch happy vs exception/manual workflows cleanly
  - [ ] **I — Interfaces**: start with CLI/API/minimal UI before multi-channel mobile/rich UI polish
  - [ ] **D — Data**: deliver simplest bounded dataset/entity type first before rare variants/formats
  - [ ] **R — Rules**: start with baseline business rule enforcement, adding complex tiering/tax/edge rules in subsequent slices
- **Anti-Layer Rule**:
  - [ ] zero horizontal slices ("DB schema story", "Backend endpoint story", "Frontend wiring story") committed as user-value backlog items

### 6. Probabilistic AI Story Acceptance & The Evals Triad (`PROBABILISTIC-ACCEPTANCE-LOCK`)
- **Three-Layer Verification Architecture**:
  - **Code-Based Assertions**: deterministic JSON Schema validity, regex formatting invariants, tool-call argument types, latency $\text{p95}$ ceiling
  - **LLM-as-Judge Grading**: versioned rubric calibrated against human SME scores; the agreement target is set per use case and risk tier (a common starting default is $\ge 85\%$) and must state the calibration sample and method
  - **Targeted Human Spot Checks**: domain SME inspection of borderline confidence bands and edge-case transcripts
- **Risk-Scoped Statistical Targets (defaults, not universal constants)**:
  $$\text{F1} = \frac{2 \cdot \text{Precision} \cdot \text{Recall}}{\text{Precision} + \text{Recall}}, \quad \text{Hallucination Rate} = \frac{N_{\text{unsupported claims}}}{N_{\text{total claims}}}$$
  - every AI acceptance threshold (eval corpus size, hallucination ceiling, F1, precision/recall, judge agreement) records: **measurement method**, **sample size / window**, **blind or open judging**, **owner**, **fallback when unmet**, and **risk-tier rationale**
  - commonly used starting defaults for high-user-impact generation: F1 $\ge 0.87$, hallucination $< 1.0\%$, judge agreement $\ge 85\%$, eval corpus sized by risk tier rather than a fixed case count; each default is re-approved with evidence before it becomes binding
  - any significance claim must state the **test**, **power**, **sample method**, and applicable scope — a bare $p < 0.05$ threshold is not an acceptance criterion by itself
  - [ ] evaluation config pinned in Git alongside the prompt/model version:
    ```yaml
    # Story AI Acceptance Gate (Evals Triad) - thresholds are risk-scoped, evidence-backed decisions
    eval_suite: evals/golden/checkout-assistant-v2.json
    corpus:
      case_count: 120                     # sized by risk tier; rationale recorded
      sampling_window: 14d
      membership_reviewed_by: qa-engineer
    thresholds:
      precision: 0.90                     # approved per use case + risk tier
      recall: 0.85
      hallucination_rate_max: 0.01
      judge_human_agreement: 0.85
      agreement_calibration_sample: 60    # human-labelled cases used to calibrate the judge
    statistical_claims:                   # required only when a significance claim is made
      test: two_proportion_z                # name the test explicitly
      power: 0.80                           # power target
      sample_method: stratified_golden_sample
    evidence_owner: qa-engineer             # accountable owner for measurement
    fallback_if_unmet: block_promotion      # action when thresholds are not met
    ```
  - thresholds without a measurement method, owner, or fallback are incomplete and block AI story sign-off

### 7. Graceful Degradation & HITL Safety Verification (`GRACEFUL-DEGRADATION-LOCK`)
- **Failure-State Completeness**:
  - [ ] timeout / rate-limit fallback tested (system degrades cleanly to deterministic rule path, cached result, or safe retry message)
  - [ ] low-confidence fallback verified (confidence $< \theta_{\text{min}}$ halts autonomous mutation and routes to HITL queue or user confirmation)
  - [ ] safety / refusal / injection-attempt handling verified cleanly without crashing session state or leaking system prompts
- **High-Stakes Domain Gate**:
  - [ ] zero autonomous finalization in financial, legal, medical, hiring, or permission-escalation workflows without explicit human confirmation

### 8. Prompt/Context Debt & Capacity Protection
- **Feature vs. Hygiene Split (default 70/30, configurable)**:
  - [ ] committed roadmap features capped at the approved feature share (default $\le 70\%$ of sprint capacity; overrides recorded with risk rationale)
  - [ ] protected hygiene share (default $\ge 30\%$) funds bugs, refactoring, and **Prompt/Context Debt**:
    - stale `AGENTS.md` / context files contradicting live codebase
    - uncalibrated LLM-as-Judge rubrics or brittle few-shot examples
    - RAG chunking decay and vector index staleness
    - bloated context windows inflating token latency and $CPVO$
  - [ ] the split is verified by `audit_backlog_readiness.py` against `thresholds_applied` (source: default/payload/cli), so an override never passes silently

### 9. Sprint Review Value Acceptance & Feedback Loop (`VALUE-ACCEPTANCE-LOCK`)
- **Three Separate Decisions (never collapsed into one sign-off)**:
  - [ ] **PO value acceptance**: confirms the increment meets Sprint Goal and outcome intent; recorded in the Value Acceptance Record with its own date and evidence
  - [ ] **QA / engineering verification**: test, mutation, eval, and security evidence owned by QA Engineer / Technical Lead; not signed by the PO on their behalf
  - [ ] **Release approval**: explicit authorized approval under `action-boundaries.yaml` before staging/PR/merge/deploy
  - [ ] feature-delivery final HITL sign-off does not replace PO value acceptance, and PO value acceptance never authorizes release
- **Outcome Over Burndown Theater**:
  - [ ] Sprint Review inspects real working increments against the Sprint Goal and production/staging telemetry — never slides or burndown charts alone
  - [ ] failed or incomplete stories return transparently to the Product Backlog without splitting fake partial credit
  - [ ] real-world user overrides (`OverrideRate = Overrides / AI_Suggestions`) and negative feedback traces trigger automatic Golden Dataset expansion tickets
- **PromQL Post-Launch Value & AI Override Telemetry**:
  ```promql
  # Monitor live human override ratio across AI-assisted backlog increments
  sum(rate(ai_user_override_total[24h])) / clamp_min(sum(rate(ai_suggestions_total[24h])), 1)
  ```
- **Feedback Loop SLAs**:
  - [ ] production override spikes ($> 15\%$ over 24h) automatically spawn a P1 DoR-ready refinement ticket (`assumptions-ledger.json` + Golden Eval regression case)
  - [ ] invalidated post-launch outcome hypotheses update the Product Goal forecast within 1 sprint cycle
  - [ ] deprecated or unused product toggles removed within their planned ISO 8601 cleanup window

### 10. Gate Review & Contract Conformance Verification Table
| Verification Gate | Target Invariant | Required Tool / Command | Pass Criteria |
| :--- | :--- | :--- | :--- |
| **Backlog DoR Gate** | 100% committed stories DoR pass | `python3 core/skills/product/manage-product-backlog/scripts/audit_backlog_readiness.py` | Exit code 0; 0 unready/chained `when` items; `thresholds_applied` recorded |
| **Capacity Split Check** | Feature share within approved cap (default 70%) | `audit_backlog_readiness.py` capacity audit | Hygiene share $\ge$ approved minimum (default 30%) for bugs & context debt |
| **Golden Eval CI Gate** | Risk-scoped eval corpus + F1/hallucination/agreement thresholds + stated measurement method | CI eval runner on golden corpus | All approved thresholds met; significance claims name test/power/sample method |
| **Mutation Test Floor** | Risk-tier mutation target (default baseline 75% mutants killed) | Language mutation runner (Stryker/mutmut) | Core business/eval logic meets the agreed risk-tier target |
| **Ticket Schema Gate** | Valid `feature-ticket.json` | `python3 core/scripts/validate-contracts.py` | Draft 2020-12 100% compliant |
| **Policy & Role Gate** | Clean PO boundaries; policy authoritative over skill `allowed-tools` | `python3 core/scripts/validate-all.py` | All configured validators pass (exit code 0) |
| **Authority Separation Gate** | PO acceptance, QA/engineering verification, release approval recorded separately | Sprint Review evidence pack | Three distinct records with distinct approvers; no conflation |

**Scope note**: the Backlog DoR and Capacity rows are satisfied by the local `audit_backlog_readiness.py` screen. CI eval, mutation, schema, policy, and authority-separation rows are owned by the corresponding CI job or human approver; the PO does not self-verify engineering evidence.
