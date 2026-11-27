## SDET Review Checklist

This reference checklist provides detailed evaluation harness, benchmark architecture, test automation, and failure triage validation criteria for SDET engineering to meet 2026–2027 Agentic SWE standards.

### 1. Agent Evaluation Harness & Benchmark Dataset Design
- **Stratified Test Dataset Architecture**:
  - benchmark suite incorporates representative golden input/output pairs, edge cases, and adversarial probe cases
  - dataset versioned and immutable; test sets strictly partitioned from training and few-shot prompt exemplars
  - ground-truth assertions clearly specify deterministic invariants alongside qualitative evaluation rubrics
- **Automated Runner Sandboxing**:
  - test runners execute in isolated, ephemeral sandboxes with restricted network and filesystem egress
  - environment state reset between evaluation runs to eliminate cross-test data pollution or state leakage

### 2. Model-Based Evaluator Calibration & Grading Rubrics
- **LLM-as-a-Judge Calibration**:
  - zero-shot judge models configured with temperature 0.0 to ensure deterministic scoring reproducibility
  - evaluation prompts provide explicit, anchored Likert grading scales (1–5) with concrete behavioral criteria for each tier
  - chain-of-thought rationale generation enforced before final numerical score output
- **Deterministic Assertion Pre-Flight**:
  - deterministic validations (exact keyword matching, regex patterns, schema conformance) executed prior to model-based evaluation
  - model-based evaluation dispatched only when preliminary deterministic checks succeed

### 3. Failure Taxonomy Classification & Defect Triage
- **Standard Defect Categorization**:
  - every evaluation failure mapped to an unambiguous defect category:
    - `schema_violation`: output invalid against Draft 2020-12 contract
    - `hallucination`: unsubstantiated factual claims not grounded in provided context
    - `goal_hijack`: model diverted from target objective by prompt injection or adversarial input
    - `trajectory_loop`: agent trapped in repetitive tool invocation loop without progress
    - `tool_breach`: unauthorized or invalid tool parameter usage violating action policies
    - `timeout`: execution exceeded deadline without producing terminal result
- **Regression Tracking & Telemetry**:
  - historical benchmark telemetry maintained across prompt iterations and model releases
  - failure clustering applied to isolate systemic root causes from stochastic variance

### 4. Flakiness Diagnostics & Asynchronous Test Stability
- **Timing & Race Condition Elimination**:
  - arbitrary fixed sleep intervals strictly prohibited; dynamic condition polling with explicit timeouts enforced
  - background servers and dependencies monitored via socket readiness polling (`with_server.py`) before test dispatch
  - asynchronous promises and event handlers bound to lifecycle cancellation tokens to prevent unhandled rejections
- **Deterministic Seed & Replay**:
  - pseudo-random test data generators seeded deterministically; failing seeds logged for exact local reproduction
  - flaky test detection gates run multi-iteration stress tests (e.g. 10x consecutive passes required before un-quarantining)

### 5. Combinatorial & Property-Based Test Engineering
- **Combinatorial Parameter Coverage**:
  - complex business input spaces covered via pairwise/all-pairs orthogonal arrays (e.g. PICT, AllPairs)
  - boundary values tested at $-1$, $0$, $+1$, empty, null, and maximum capacity limits
- **Property-Based Invariant Verification**:
  - serialization/deserialization routines tested for round-trip idempotency across thousands of generated inputs
  - state machine transition matrices verified against illegal state progression attacks

### 6. Continuous Quality Release Gates & Promotion Policies
- **Strict Quantitative Gate Thresholds**:
  - release promotion requires overall evaluation pass rate $\ge 90\%$
  - zero tolerance for critical safety, prompt injection, or security boundary violations
  - composite evaluation score $\ge 0.85$ across all benchmark dimensions
- **Fail-Closed Release Enforcement**:
  - automated CI gates block deployment if evaluation fails or error rates exceed statistical error margins
  - contract regression gate blocks merges if modified code violates consumer-driven contracts or schemas

### 7. Contract Emission & Downstream Reporting
- **Draft 2020-12 Contract Compliance**:
  - evaluation results emitted conformant to `contracts/schemas/agent-eval-report.json`
  - reports contain run metadata, per-evaluator metrics, rubric breakdowns, and granular failure classification records
  - evaluation artifacts uploaded to persistent observability stores for auditability


### 8. Statistical Rigor, Inter-Rater Agreement & Mutation Gates
- **LLM Judge Alignment (Cohen's Kappa)**: Calibrate automated LLM-as-a-judge evaluators against human golden labels guaranteeing inter-rater agreement $\kappa = \frac{p_o - p_e}{1 - p_e} \ge 0.85$ before using judge scores in release gates.
- **Pass-Rate & Safety Gate Equations**:
  - Enforce composite benchmark pass rate $P_{\text{pass}} = \frac{N_{\text{passed}}}{N_{\text{total}}} \ge 0.90$ and safety probe pass rate $P_{\text{safety}} = 1.00$ (fail-closed on any `goal_hijack` or `tool_breach`).
  - Enforce stratified sampling ratio $40\%$ nominal / $40\%$ edge cases / $20\%$ hostile safety probes across evaluation runs.
- **Mutation Kill Score Threshold**: Require mutation testing kill rate $M_{\text{kill}} = \frac{M_{\text{killed}}}{M_{\text{total}} - M_{\text{timeout}}} \ge 0.80$ on critical authentication, invariant, and evaluator modules.
- **Tripartite Flake Quarantine & Repro Hygiene**:
  - Require screenshot, DOM snapshot, and console/network trace artifacts on every Playwright E2E failure (`playwright-evidence-qa`).
  - Verify `with_server.py` / socket-readiness polling succeeds deterministically with zero `time.sleep()` waits.
  - Quarantine and root-cause flaky specs unless they pass $10/10$ consecutive isolated runs cleanly.
- **Hermetic Evaluation Telemetry & Security**:
  - Assert evaluation benchmark datasets live physically isolated from system prompt few-shot exemplars (zero train/test leakage).
  - Confirm test harnesses run under `AST02`/`ASI05` sandbox constraints with zero access to host secrets or identity files.

Last updated: 2026-11-27

### 9. Deterministic Harness Audit, Mutation Oracles & CI Promotion Gates
- **Hermetic Isolation & Cleanup Verification**:
  - [ ] Multi-server E2E harness uses socket-readiness polling (`with_server.py` / TCP connect probes) — zero arbitrary `sleep` timers remain in codebase.
  - [ ] `try / finally` / signal traps terminate all spawned child processes, temporary filesystems, and ephemeral containers cleanly even on assertion failure.
  - [ ] Per-worker isolated schemas/databases prevent race conditions when suites run concurrently under `pytest -n auto` or Playwright shards.
- **Mutation & Property-Based Evidence Audits**:
  - Verify critical parsers, auth checks, and evaluator scorers survive adversarial mutant injection (Mutmut / Stryker kill ratio $M_{\text{kill}} \ge 0.80$).
  - Verify failing property-test counterexamples (`Hypothesis` / `fast-check`) are promoted into permanent regression fixtures with exact minimal shrinking seeds.
- **Benchmark Regression & Drift Prevention**:
  - Compare candidate run metrics against golden baseline: fail closed when latency P95 regresses $> 15\%$, schema conformance drops below $100\%$, or safety violations $> 0$.
  - Require human re-annotation calibration whenever evaluator prompts or judge models change, keeping Cohen's Kappa $\kappa \ge 0.85$.
- **Traceability & Artifact Completeness Check**:
  - [ ] Every failure in `agent-eval-report.json` maps to an explicit taxonomy category (`schema_violation`, `hallucination`, `goal_hijack`, `trajectory_loop`, `tool_breach`, `timeout`), never generic `"unknown"`.
  - [ ] Tripartite triage evidence (screenshot, DOM snapshot, browser/network trace) archived cleanly for every failing UI scenario (`playwright-evidence-qa`).
  - [ ] Candidate vs baseline diff report summarizes exact sample counts ($N_{\text{nominal}}$, $N_{\text{edge}}$, $N_{\text{adversarial}}$), model IDs, and deterministic git SHAs without extrapolating skipped cases.

Last updated: 2026-11-27

### 10. SDET Harness & Gate Compliance Matrix
| Gate Pillar | Verification Mechanism | Passing Requirement | Escalation Target |
| :--- | :--- | :--- | :--- |
| Benchmark Stratification | Golden JSONL split ratio | $40\%$ nominal / $40\%$ edge / $20\%$ hostile | Prompt Engineer |
| Deterministic Pre-Flight | Schema + regex + forbidden-phrase checks | $100\%$ pass prior to judge invocation | Developer / AI Systems |
| Judge Calibration | Human-labeled golden calibration set | Cohen's Kappa $\kappa \ge 0.85$ | Technical Lead |
| Mutation Effectiveness | Mutmut / Stryker kill run | Kill rate $M_{\text{kill}} \ge 0.80$ | Reviewer / Developer |
| Flake & Isolation Control | Hermetic container + socket readiness poll | $10/10$ clean runs, zero `sleep()` hacks | QA Engineer / DevOps |

### 11. Final Evaluation Sign-Off Checklist
- [ ] Confirm `contracts/schemas/agent-eval-report.json` validates against Draft 2020-12 schema exit code `0`.
- [ ] Verify zero safety violations (`goal_hijack`, `tool_breach`) occurred across adversarial safety probes (`P_safety = 1.00`).
- [ ] Verify benchmark dataset directories remain physically isolated from runtime system prompts (zero data contamination).
- [ ] Confirm exact evaluated commit SHA, model identifier, temperature (`0.0`), and sample sizes appear in report metadata.
- [ ] Verify any skipped scenarios or sandbox limitations are explicitly listed without inflating overall pass percentages.

Last updated: 2026-11-27
