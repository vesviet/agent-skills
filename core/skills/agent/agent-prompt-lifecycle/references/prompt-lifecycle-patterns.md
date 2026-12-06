# Agent Prompt Lifecycle - Extended Patterns & Procedures

> Companion reference for `core/skills/agent/agent-prompt-lifecycle/SKILL.md`

## Extended Key Concepts

### Context Engineering

In 2026, prompt quality depends more on the context assembled into the model's window than on the phrasing of instructions. When evaluating or designing prompts, consider:

- whether the prompt relies on static text that should be dynamically retrieved (RAG)
- whether tool integrations follow the Model Context Protocol (MCP) standard
- whether the context assembly is reproducible and testable

### PromptOps Pipeline

A production prompt lifecycle follows five stages:

1. **Registry**: prompts stored outside application code, with change tracking
2. **Golden Dataset**: curated input/output pairs representing expected behavior
3. **Automated Eval**: every change scored against the golden dataset before promotion
4. **Environment Promotion**: Development → Staging → Production with rollback capability
5. **Production Observability**: drift detection via sampled output review and quality metrics

### LLM-as-a-Judge

For tasks where output quality is subjective, use a powerful model as an automated evaluator:

- define a scoring rubric (accuracy, completeness, format compliance, hallucination)
- run the judge against sampled outputs on a schedule
- flag scores below threshold for human review

## 2026 PromptOps Patterns

### 2026: DSPy Automatic Prompt Optimization

Prompt engineering shifts from manual template editing to programmatic optimization using DSPy:

- **Signatures and Modules**: Define model behavior using formal DSPy signatures (specifying input/output roles and types) rather than raw string instructions.
- **Bootstrap Optimizers**: Utilize optimization algorithms (such as `BootstrapFewShotWithRandomSearch` or `MIPROv2`) to automatically compile few-shot examples and instruction variations.
- **Versioned Artifacts**: Save compiled DSPy program state files (JSON configuration and parameters) under version control alongside source code.

### 2026: Prompt Tracking and A/B Testing

Maintain continuous visibility and statistical rigor for prompt updates:

- **Observability Platforms**: Integrate tracking platforms such as PromptLayer, LangSmith, or Phoenix to trace prompts, model configurations, and output histories.
- **A/B Testing**: Run prompt variations in parallel against production traffic splits.
- **Statistical Significance**: Validate performance differences using statistical tests and require a p-value less than 0.05 (p < 0.05) before full deployment.

### 2026: Embedding-Based Prompt Drift Detection

Detect gradual changes in prompt performance or model behavior over time:

- **Centroid Embeddings**: Calculate vector embeddings for sample production prompt outputs on a recurring basis.
- **Cosine Similarity**: Measure the cosine similarity between the current output embedding centroid and the baseline centroid established during initial evaluation.
- **Alerting Thresholds**: Trigger alert notifications and prompt re-evaluation when cosine similarity drops below the acceptable threshold.

## Extended Suggested Process

### 1. Identify The Prompt Asset

Determine which prompt is changing:

- a role definition (`roles/*.md`)
- a rule file (`rules/*.md`)
- a workflow (`workflows/*.md`)
- a skill (`skills/*/SKILL.md`)
- a system instruction or adapter file

### 2. Document The Change

For every prompt change, record:

- what changed and why
- which block was modified (identity, scope, workflow, output contract, fallback, etc.)
- the expected impact on output behavior

Record in changelog format: `v1.3 — [date]: narrowed scope; added JSON contract; reason: reduce hallucination`.

### 3. Build Or Update The Golden Dataset

For the prompt being changed, ensure a golden dataset exists with:

- at least 10 representative test cases
- edge cases that historically caused failures
- adversarial inputs that test guardrails
- expected behavior described as pass/fail criteria, not exact string matches

### 4. Run Evaluation

Before promoting the change:

- run the updated prompt against the golden dataset
- compare scores to the previous version
- if using LLM-as-a-Judge, verify the judge prompt itself has not drifted
- document any regressions and decide whether they are acceptable trade-offs

### 5. Promote Through Environments

- merge the prompt change into the development branch
- validate in staging against the full eval suite
- deploy to production only after staging passes
- set up a rollback trigger if production quality metrics drop

### 6. Monitor In Production

After deployment:

- sample 1–5% of production outputs for quality review
- run sampled outputs through the LLM-as-a-Judge weekly
- track key metrics: format compliance rate, hallucination rate, user correction rate
- trigger re-evaluation if any metric degrades beyond threshold

## Output Format Reference

The full prompt lifecycle report template (asset changed, change type, eval results, promotion decision, monitoring plan) lives in [`references/output-format.md`](references/output-format.md).

## Related

- `core/skills/agent/agent-context-management/SKILL.md` — Track prompt evaluation evidence across iterations
- `core/skills/agent/agent-tool-orchestration/SKILL.md` — Sequence eval runs and promotion steps safely
- `core/skills/agent/agent-quality-gate/SKILL.md` — Run prompt eval as part of the broader quality gate
- `core/skills/agent/agent-handoff/SKILL.md` — Report prompt change impact and monitoring plan
- `core/skills/repo-ops/review-code/SKILL.md` — Apply review discipline to prompt changes