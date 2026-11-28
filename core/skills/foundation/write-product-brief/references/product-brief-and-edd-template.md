# Product Brief & Evaluation-Driven Development (EDD) Reference

Companion guide for `write-product-brief` integrating Jobs-to-be-Done framing, Evaluation-Driven Development (EDD), EU AI Act risk classification, and `solution-brief.json` handoff mapping.

## 1. Anti-Feature-Factory Guardrails
- **Outcome Anchor**: Every brief opens with the underserved customer job (`When <situation>, I want to <motivation>, so I can <measurable outcome>`) and explicit baseline metrics.
- **At Least 3 Explicit Non-Goals**: Name adjacent features, customer segments, or edge automations intentionally excluded from this release.
- **Preserved Behavior Contract**: Document existing system behaviors and SLAs that MUST remain invariant across the change.

## 2. Evaluation-Driven Development (EDD) AI Specification Block
When any LLM, agent, or ML component is in scope, specify before handoff:
1. **EU AI Act Risk Tier** (first line of AI section): `High-Risk (Annex III)`, `Limited-Risk (Article 50)`, or `Minimal-Risk`.
2. **4-Pillar Eval Rubric**:
   - *Capability*: accuracy/F1 on niche domain tasks.
   - *Generation Quality*: factual grounding & citation faithfulness.
   - *Instruction Following*: JSON schema & refusal adherence.
   - *Cost & Latency*: TTFT/p95 ceiling and $CPVO$ target.
3. **Fail-Closed Deterministic Fallback**: What happens when confidence $< \theta$, provider times out, or guardrails block? Never allow fail-open in High-Risk paths.

## 3. Mapping Brief Sections to `contracts/schemas/solution-brief.json`
| Markdown Section | Schema Field | Purpose |
| :--- | :--- | :--- |
| `## Objective` | `problem_statement`, `preserved_behavior` | Strategic problem & non-regression bounds |
| `## Scope` | `in_scope`, `out_of_scope`, `affected_users` | Guarded boundary for Architect & PO |
| `## Acceptance` | `acceptance_criteria` | Verifiable deterministic & probabilistic gates |
| `## Trade-Offs` & `## Handoff` | `trade_offs`, `risks`, `produced_by_role` | Decision rationale & residual risk |
