## Product Owner Review Checklist

This reference checklist establishes SOTA 2026–2027 operational verification gates for AI-Native Product Ownership: Scrum Product Goal and Sprint Goal coherence, DEEP backlog hygiene, 10-point Definition of Ready (DoR) and Definition of Done (DoD) enforcement, SPIDR vertical slicing, Evals Triad probabilistic acceptance, graceful degradation, prompt/context debt governance, and empirical Sprint Review value acceptance.

### 1. Product Goal & Sprint Goal Coherence (`PRODUCT-GOAL-LOCK` / `SPRINT-GOAL-LOCK`)
- **Unbroken Goal Lineage**:
  - [ ] active Sprint Goal articulates a singular measurable user or business outcome (not "finish 14 tickets")
  - [ ] every committed Sprint Backlog item traces directly to the active Sprint Goal or explicit 30% operational resilience allocation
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
4. [ ] Atomic BDD Given/When/Then acceptance criteria obeying the Single-Action Invariant (`When` has 1 action verb)
5. [ ] Explicit **Negative & Exception Cases** with system state / failure guarantees defined
6. [ ] Vertically sliced end-to-end (`VERTICAL-SLICE-LOCK`) — deliverable and testable independently
7. [ ] External dependencies, contracts, and test data prerequisites resolved or explicitly stubbed
8. [ ] Bounded effort ($\le 1\text{--}3$ engineering days per slice)
9. [ ] Security, privacy, and compliance triggers assessed (`data-classification.yaml`, GDPR legal basis if PII present)
10. [ ] For AI stories: Golden Eval dataset reference, statistical thresholds, HITL trigger, and graceful degradation behavior specified

### 4. 10-Point Definition of Done (DoD) Enforcement (`DOD-ENFORCEMENT-LOCK`)
Verify 10/10 criteria at Sprint Review; zero waivers allowed for schedule optics:
1. [ ] Automated unit, integration, and contract tests passing 100% (exit code 0) in CI
2. [ ] AI/agentic core logic satisfies mutation testing score baseline ($\ge 75\%$ mutants killed)
3. [ ] Linting, formatting, static analysis, and build checks pass with zero blocking warnings
4. [ ] Security scan and OWASP ASI/AST10 checks pass; zero leaked credentials or unsafe egress
5. [ ] Preserved behavior regression suite verified clean (zero silent regressions)
6. [ ] Production observability telemetry emitted (latency p95/p99, error counters, structured logs)
7. [ ] For AI features: CI Evals Triad passed against Golden Dataset with zero $> 2.0\%$ regression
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
  - **LLM-as-Judge Grading**: versioned rubric calibrated against human SME scores ($\ge 85\%$ agreement)
  - **Targeted Human Spot Checks**: domain SME inspection of borderline confidence bands and edge-case transcripts
- **Statistical Quality Formula & Targets**:
  $$\text{F1} = \frac{2 \cdot \text{Precision} \cdot \text{Recall}}{\text{Precision} + \text{Recall}} \ge 0.87, \quad \text{Hallucination Rate} = \frac{N_{\text{unsupported claims}}}{N_{\text{total claims}}} < 1.0\%$$
  - [ ] evaluation config pinned in Git alongside the prompt/model version:
    ```yaml
    # Story AI Acceptance Gate (Evals Triad)
    eval_suite: evals/golden/checkout-assistant-v2.json
    min_cases: 100
    thresholds:
      precision: 0.90
      recall: 0.85
      hallucination_rate_max: 0.01
      judge_human_agreement: 0.85
    ```

### 7. Graceful Degradation & HITL Safety Verification (`GRACEFUL-DEGRADATION-LOCK`)
- **Failure-State Completeness**:
  - [ ] timeout / rate-limit fallback tested (system degrades cleanly to deterministic rule path, cached result, or safe retry message)
  - [ ] low-confidence fallback verified (confidence $< \theta_{\text{min}}$ halts autonomous mutation and routes to HITL queue or user confirmation)
  - [ ] safety / refusal / injection-attempt handling verified cleanly without crashing session state or leaking system prompts
- **High-Stakes Domain Gate**:
  - [ ] zero autonomous finalization in financial, legal, medical, hiring, or permission-escalation workflows without explicit human confirmation

### 8. Prompt/Context Debt & 70/30 Capacity Protection
- **70/30 Sprint Allocation Rule**:
  - [ ] committed roadmap features capped at $\le 70\%$ of sprint capacity
  - [ ] $\ge 30\%$ capacity protected for bugs, refactoring, and **Prompt/Context Debt**:
    - stale `AGENTS.md` / context files contradicting live codebase
    - uncalibrated LLM-as-Judge rubrics or brittle few-shot examples
    - RAG chunking decay and vector index staleness
    - bloated context windows inflating token latency and $CPVO$

### 9. Sprint Review Value Acceptance & Feedback Loop (`VALUE-ACCEPTANCE-LOCK`)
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
| **Backlog DoR Gate** | 100% committed stories DoR pass | `python3 core/skills/product/manage-product-backlog/scripts/audit_backlog_readiness.py` | Exit code 0; 0 unready/chained `when` items |
| **Capacity 70/30 Check** | Feature share $\le 70\%$ | `audit_backlog_readiness.py` capacity audit | $\ge 30\%$ preserved for bugs & context debt |
| **Golden Eval CI Gate** | $\ge 100$ cases, F1 $\ge 0.87$, Halluc. $< 1\%$ | CI eval runner on golden corpus | All statistical thresholds met ($p < 0.05$) |
| **Mutation Test Floor** | $\ge 75\%$ mutants killed | Language mutation runner (Stryker/mutmut) | Core business/eval logic $\ge 75\%$ |
| **Ticket Schema Gate** | Valid `feature-ticket.json` | `python3 core/scripts/validate-contracts.py` | Draft 2020-12 100% compliant |
| **Policy & Role Gate** | Clean PO boundaries | `python3 core/scripts/validate-all.py` | 21/21 validators pass (exit code 0) |
