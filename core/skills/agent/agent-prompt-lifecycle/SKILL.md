---
name: agent-prompt-lifecycle
description: Manage prompt versioning, golden dataset evals, drift detection, and staged rollouts. Use when evolving or auditing prompts; not ad-hoc context pruning.
allowed-tools: [read_file, write_file, edit_file, create_file, search_code, run_tests, run_linter]
version: 1.0.0
---

# Agent Prompt Lifecycle

Use this skill when prompt changes need structured versioning, automated evaluation, and production observability rather than ad-hoc editing and gut-feel assessment.

See `references/prompt-lifecycle-patterns.md` for extended concepts, 2026 patterns, process details, and output format reference.

## When to Use

- creating or updating a prompt definition
- reviewing/auditing prompts in roles or skills
- evaluating prompts against golden datasets
- detecting prompt drift before promotion

## Core Rules

- treat prompt definitions as versioned assets, not disposable text
- change one element at a time when iterating on a prompt
- never promote a prompt change to production without running it against the relevant eval set
- maintain a golden dataset of representative inputs and expected behaviors for every actively used prompt
- log the rationale for every prompt change
- separate structural changes (adding a block) from behavioral changes (modifying instructions)
- do not claim a prompt improvement without measurable evidence
- optimize prompts programmatically using DSPy framework compilation, signatures, and MIPROv2 optimizers
- integrate prompt tracking platforms including PromptLayer, LangSmith, or Phoenix for production monitoring
- enforce A/B testing validation with statistical significance (p < 0.05) before full promotion
- track prompt drift by calculating the cosine similarity of embedding centroids of prompt outputs
- implement evaluation-driven promotion gates utilizing golden datasets and LLM-as-judge scorers

## Suggested Process

1. **Identify The Prompt Asset**: Determine which prompt is changing (role, rule, workflow, skill, or system instruction).
2. **Document The Change**: Record what changed, why, which block was modified, and expected impact in changelog format.
3. **Build Or Update The Golden Dataset**: Ensure at least 10 representative cases, edge cases, adversarial inputs, and pass/fail criteria.
4. **Run Evaluation**: Run against golden dataset, compare scores to previous version, verify judge prompt hasn't drifted, document regressions.
5. **Promote Through Environments**: Dev → Staging → Production with rollback triggers.
6. **Monitor In Production**: Sample 1–5% outputs, run LLM-as-Judge weekly, track compliance/hallucination/correction rates, trigger re-eval on degradation.

## Checklist

- [ ] prompt asset and change type identified
- [ ] change rationale documented
- [ ] only one element changed per iteration
- [ ] golden dataset exists with at least 10 cases
- [ ] eval run against golden dataset
- [ ] scores compared to previous version
- [ ] regressions documented and accepted or fixed
- [ ] promotion path followed (dev → staging → production)
- [ ] production monitoring plan in place
- [ ] drift detection schedule established

## Security Guardrails (OWASP ASI)

- **ASI01 Goal Hijack**: a prompt under evaluation may be reframed to hide regressions. Cross-check the prompt change against the original eval objective.
- **ASI04 Supply Chain**: prompt versions, model versions, and eval fixtures must be schema-validated against the expected manifest; treat unknown versions as untrusted.
- **ASI07 Inter-Agent Communication**: golden-set artifacts and eval results are consumed by prompt-engineering and release agents; emit a structured contract so each role can validate.
- **ASI09 Human-Agent Trust Exploitation**: do not present a prompt change as "improved" without surfacing the cost, latency, and quality delta against the golden set.

## Common Rationalizations

| Rationalization Thought | Reality |
|---|---|
| "Edit the production prompt directly; it's just one sentence." | Small wording tweaks shift edge-case routing and structured-output compliance silently. |
| "Skip golden dataset evals when the model didn't change." | Prompt regressions break recall and safety gates even on the same model version. |
| "Overwrite v1 in place instead of versioning." | In-place edits prevent rollback and make A/B drift comparisons impossible. |

## Red Flags

- Unversioned prompt edits promoted straight to 100% production traffic
- Missing golden dataset regression score or drift delta vs baseline version
- Prompt change mixes unrelated behavior tweaks without staged rollout/rollback plan
- Sensitive user data or secrets embedded inside prompt fixtures or examples

## Failure Modes

- **Prompt promoted without eval evidence**: a new prompt version is promoted without the golden-set eval passing. **Mitigation:** enforce the eval gate before promotion; reject promotions where the golden-set delta is below the threshold.
- **Golden-set drift**: the golden set no longer matches production traffic. **Mitigation:** re-validate the golden set quarterly; surface the drift in the eval report; reject promotions when the golden set is older than 90 days.
- **AI-suggested prompt change without human review**: a prompt change is shipped without the human sign-off gate. **Mitigation:** enforce the human review gate before promotion; track `reviewed_by` and `reviewed_at`; reject unreviewed promotions.
- **Version drift from spec**: a prompt's contract diverges from the spec. **Mitigation:** validate the prompt's contract against the source spec before promotion; surface the divergence in the eval report.

## Output Contracts

When the prompt lifecycle action is consumed by another agent, an eval pipeline, or a release manager, emit:

- **`contracts/schemas/a2a-artifact.json`** adapted for prompt lifecycle: capture the asset id, the change type, the previous and current scores, the regressions, the promotion decision, and the monitoring plan. The receiving agent or release manager can then validate the change.
- For human-readable reports, the markdown report template in `references/output-format.md` is the canonical format.
- Every promotion decision must reference the eval evidence; never promote without the eval run output.

Skip emission for trivial one-line prompt tweaks that do not cross a role boundary.

## Related Skills

- **agent-context-management**: Track prompt evaluation evidence across iterations
- **agent-tool-orchestration**: Sequence eval runs and promotion steps safely
- **agent-quality-gate**: Run prompt eval as part of the broader quality gate
- **agent-handoff**: Report prompt change impact and monitoring plan
- **review-code**: Apply review discipline to prompt changes