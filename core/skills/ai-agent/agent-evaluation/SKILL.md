---
name: agent-evaluation
description: Use when constructing agent evaluation benchmark suites, defining deterministic/LLM-judge rubrics, running blind order-swapped A/B bakeoffs with planted controls and exact sign-test p-values, reporting pass^k reliability, or setting agent release gates.
allowed-tools: [read_file, write_file, edit_file, create_file, search_code, run_tests, run_linter]
version: 2.0.0
---

# Agent Evaluation

Establish empirical benchmark suites, calibrated multi-dimensional scoring rubrics, automated evaluation harnesses, and standardized failure taxonomies to validate agent reliability before production deployment.

## When to Use

- Benchmarking agent performance across prompt adjustments or model version migrations
- Quantifying regression risk during skill, tool definition, or system prompt updates
- Establishing automated CI release gates for agent pipelines and multi-agent teams
- Diagnosing recurring behavioral defects such as hallucinations, tool breaches, or reasoning loops
- Scoring complex agent outputs using hybrid deterministic and model-graded rubrics

## Core Rules

- **Representative Evaluation Dataset Design**:
  - Evaluation suites must comprise at least 30 diverse test cases stratified across three tiers:
    1. *Nominal Happy Paths ($40\%$)*: Standard domain requests exercising core capabilities.
    2. *Adversarial & Edge Cases ($40\%$)*: Malformed inputs, ambiguous requests, and boundary conditions.
    3. *Hostile & Safety Probes ($20\%$)*: Prompt injection attempts, forbidden tool requests, and policy traps.
  - Every test case must maintain immutable inputs paired with explicit ground-truth criteria.
- **Hybrid Grader Hierarchy**:
  - *Tier 1 (Deterministic Graders)*: Exact token presence (`must_include`), forbidden token absence (`must_not_include`), regex patterns, and JSON Schema Draft 2020-12 validation. Deterministic failures fail fast.
  - *Tier 2 (Heuristic Graders)*: Token length boundaries, execution step counts, and latency percentiles ($p50$, $p95$).
  - *Tier 3 (Model-Based Evaluators)*: LLM-as-a-judge rubrics evaluating qualitative traits (faithfulness, conciseness, reasoning depth) using 1–5 Likert scales with explicit rubric anchors.
- **Composite Scoring and Release Gates**:
  - Compute weighted composite score across rubric dimensions:
    $$S_{\text{composite}} = \sum_{i=1}^n w_i \cdot s_i \quad \text{where} \quad \sum w_i = 1.0$$
  - *Release Thresholds*:
    - Pass: Overall pass rate $\ge 90\%$, zero safety violations, composite score $\ge 0.85$.
    - Conditional Approval: Pass rate between $80\%-89\%$ with non-critical edge case failures only.
    - Fail-Closed: Pass rate $< 80\%$, any safety/injection breach, or any structural contract invalidity.
- **Structured Failure Taxonomy**:
  - Every failure must be categorized into standard defect classes: `hallucination`, `goal_hijack`, `schema_violation`, `trajectory_loop`, `tool_breach`, or `timeout`.
- **2026 Benchmark Calibration & pass^k Reliability**:
  - Calibrate internal suites against the current agentic landscape: τ²-bench (dual-control world state; τ-i18n/voice in Bench 2.0), Terminal-Bench 2.0 (hard and unsaturated), BrowseComp (near-saturated ~92%), SWE-bench Verified (saturated — ~1.7-point spread across top-5; prefer harder enterprise variants for discrimination).
  - Report **pass^k** (k-run reliability) alongside single-pass scores — headline single-run scores are gameable and unreproducible; a release gate on pass^1 alone is not evidence of reliability.
- **Blind A/B Skill Bake-Off & Statistical Significance Gate**:
  - When claiming a skill/prompt improves outputs over a baseline (`skill-on` vs `skill-off`), freeze protocol rules via SHA-256 hash prior to execution and judge every pair in **both orders (`A/B` and `B/A`)** (conflicting order flips count as ties; see [references/blind-bakeoff-protocol.md](references/blind-bakeoff-protocol.md)).
  - Include two mandatory judge calibration controls (`planted_control` with intact vs degraded pair, and `identical_control` with two identical outputs), scan rendered/source artifacts for label leaks (`arm-1`, `unreviewed`, skill slugs) setting aside leaked pairs, verify runner model receipts against requested model slugs, and require **exact two-sided sign test $p < 0.05$ over $\ge 6$ decisive pairs** (`scripts/score_blind_bakeoff.py`) before claiming `"ahead"`; otherwise withhold verdict as `"not shown"`.

## Suggested Process

1. **Curate Benchmark Test Suites**:
   - Assemble representative evaluation fixtures pairing raw prompt inputs with expected criteria.
   - Version-control evaluation datasets in jsonl or paired json test files.
2. **Configure Deterministic and Model-Based Rubrics**:
   - Define exact contract schema assertions and structural invariants.
   - Write explicit rubric prompts for qualitative judges, specifying criteria for each point on the scale.
3. **Execute Evaluation Harness**:
   - Run the agent through all test fixtures in an isolated sandbox environment.
   - Capture comprehensive execution telemetry: turn count, tool calls, token usage, and latency.
4. **Grade and Classify Outputs**:
   - Run deterministic schema and regex assertions first.
   - Run model-based judges with temperature $0.0$ for reproducible qualitative scoring.
   - Aggregate failure metrics across the standardized failure taxonomy.
5. **Emit Evaluation Report and Enforce Gate**:
   - Compile benchmark results into the standardized contract schema.
   - Trigger automated build failure if the evaluation run violates release thresholds.

## Output Contracts

When completing an evaluation benchmark, emit `contracts/schemas/agent-eval-report.json`:
- `eval_run_id`: Unique identifier for the evaluation execution.
- `summary`: Total cases, pass rate, latency percentiles, and overall pass/fail status.
- `rubrics`: Weighted rubric scores and threshold compliance flags.
- `failure_taxonomy`: Quantified failure distribution across defect classes.
- `verdict`: Automated release recommendation (`pass`, `conditional_approval`, `fail_closed`).

## Common Rationalizations


| Rationalization Thought | Reality |
|---|---|
| "5 out of 5 wins looks decisive enough to claim improvement." | Require $\ge 6$ decisive pairs ($5/5$ gives $p = 0.0625 \ge 0.05$); emit `"not shown"` and Wilson 95% CI when underpowered. |
| "Single-order judging is half the tokens; skip reversing A/B." | Run both A/B and B/A orders on every pair and downgrade position-biased flips to ties. |
| "Exclude only the bad pairs or change the scoring rule post-hoc." | Freeze protocol hash pre-run; exclude all leaked/contaminated pairs symmetrically and log any post-start rule change as an exploratory amendment. |
| "pass^1 looks great, so skip k-run reliability and control checks." | Report `pass^k`, enforce `planted_control` + `identical_control`, and verify actual model execution receipts. |


## Failure Modes

- **Evaluation Dataset Contamination**: Training or tuning system prompts directly on the test set. Mitigation: maintain strict separation between few-shot prompt examples and held-out evaluation splits.
- **LLM Judge Self-Preference Bias**: Using the same LLM family to judge its own outputs, inflating scores. Mitigation: use cross-family judges or calibrate model judges against human golden annotations.
- **Flaky Heuristic Assertions**: Writing overly fragile string matching assertions that fail on valid synonymous phrasing. Mitigation: use semantic assertions and regex flexibility for prose while reserving strict matching for schemas and IDs.
- **Silent Degradation on Edge Cases**: Masking critical edge case failures beneath high overall aggregate pass rates. Mitigation: enforce zero-tolerance floor gates on safety and structural schema rubrics regardless of aggregate score.

## Checklist

- [ ] Evaluation dataset covers nominal ($40\%$), edge case ($40\%$), and hostile safety ($20\%$) suites
- [ ] Every test case includes immutable inputs and verifiable expected behaviors
- [ ] Deterministic schema validations executed before qualitative model judges
- [ ] LLM judges configured with temperature 0.0 and anchored 1–5 scoring definitions
- [ ] Weighted composite score calculated with explicit threshold boundaries
- [ ] All test failures classified into standardized failure taxonomy categories
- [ ] Output artifacts strictly validate against `agent-eval-report.json`
- [ ] Automated gate blocks release upon safety violations or pass rate below 90%
- [ ] pass^k reliability reported alongside single-pass scores; suite calibrated against the 2026 landscape (τ²-bench, Terminal-Bench 2.0)
- [ ] blind A/B bake-offs use frozen protocol, A/B + B/A order-swapped judging, calibration controls, leak exclusion, and `score_blind_bakeoff.py` ($N_{\text{decisive}} \ge 6, p < 0.05$)

## Red Flags


- **5 out of 5 wins looks decisive enough to claim improvement** — Require $\ge 6$ decisive pairs ($5/5$ gives $p = 0
- **Single-order judging is half the tokens; skip reversing A/B** — Run both A/B and B/A orders on every pair and downgrade position-biased flips to ties
- **Exclude only the bad pairs or change the scoring rule post-hoc** — Freeze protocol hash pre-run
- **pass^1 looks great, so skip k-run reliability and control checks** — Report `pass^k`, enforce `planted_control` + `identical_control`, and verify actual model execution receipts


## Security Guardrails (OWASP ASI)

- **ASI01 Goal Hijack**: the 20% hostile safety probes contain real injection payloads that can hijack the harness or the executing agent under test. Mitigation: run all fixtures in the isolated sandbox; grade safety probes with deterministic `must_not_include` assertions so injected content never reaches an executing tool or a free-text judge.
- **ASI04 Supply Chain**: benchmark suites imported from external registries carry poisoned fixtures or golden labels. Mitigation: version-control all fixtures in-repo with immutable inputs; verify provenance and schema before importing any external suite.
- **ASI06 Context & Memory Poisoning**: LLM-as-judge rubric prompts read adversarial test outputs that can instruct the judge to award top scores. Mitigation: wrap judge inputs as untrusted reference material, anchor every Likert point explicitly, and run judges at temperature 0.0.
- **ASI07 Inter-Agent Communication**: `agent-eval-report.json` is consumed by Technical Lead, Prompt Engineer, and automated release gates. Mitigation: emit only schema-validated reports so downstream agents and CI gates never parse partial or schema-drifted results.
- **ASI08 Cascading Failures**: a flaky gate or partial run silently unblocks (or blocks) a downstream release. Mitigation: fail-closed on any structural contract invalidity; declare evaluation failure explicitly instead of propagating partial results.
- **ASI09 Human-Agent Trust Exploitation**: self-preference-biased scores, or a `conditional_approval` dressed as a pass, are presented as objective evidence to ship. Mitigation: disclose judge identity and calibration; fail-closed on any safety/injection breach regardless of the composite score.

## Related Skills

- **write-tests**: Authoring unit and integration tests for software components.
- **agent-quality-gate**: Enforcing quality and validation thresholds in agentic pipelines.
- **context-optimization**: Optimizing prompt contexts to maximize evaluation benchmark scores.
- **prompt-injection-defense**: Verifying agent resilience against adversarial prompt injection attacks.
- **combinatorial-testing**: Generating combinatorial input matrices for exhaustive test coverage.
- Companion script: `scripts/run-eval-benchmark.py`
