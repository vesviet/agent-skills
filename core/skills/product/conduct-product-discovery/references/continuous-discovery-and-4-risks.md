# Continuous Product Discovery & Four Product Risks Reference

Reference methodology for `conduct-product-discovery`, synthesizing Silicon Valley Product Group (SVPG) Four Product Risks, Teresa Torres Continuous Discovery Habits (OST), Evaluation-Driven Discovery, and Assumption Scoring.

## 1. SVPG Four Product Risks Testing Matrix

| Risk Dimension | Core Question | Cheapest Reliable Experiment | Minimum Evidence Bar |
| :--- | :--- | :--- | :--- |
| **Value Risk** | Will customers choose/pay for this outcome? | Fake-door test, smoke test landing page, prior-workflow cost audit | Measurable CTA click-through or observed workaround spend |
| **Usability Risk** | Can users complete the task without guidance? | Unmoderated clickable prototype (Figma / GenUI sandbox) with 5–8 users | $\ge 80\%$ unassisted task completion within time budget |
| **Feasibility Risk** | Can engineers & models hit SLA, accuracy, and cost bounds? | Time-boxed technical spike + 25-case real-data model interview | Hits target latency/accuracy floor inside $CPVO$ ceiling |
| **Viability Risk** | Does it fit legal, privacy, compliance, margin, and support? | EU AI Act risk check, GDPR legal basis review, 80/20 TCO sheet | Legal/Compliance sign-off + Gross Margin $\ge 60\%$ |

## 2. Automated Signal Mining & Triangulation

Do not rely solely on scheduled quarterly interviews. Maintain a weekly cadence blending:
1. **Behavioral Telemetry**: funnel drop-off steps, rage-clicks, AI override/undo rates, fallback trigger counts.
2. **Unstructured Voice Mining**: clustered support tickets, churn exit notes, sales lost-deal transcripts.
3. **Structured Discovery Interviews**: focused strictly on historical workflow execution (*"Walk me through the last time X broke"*) rather than speculative pitch feedback.

Every mined cluster must tag **Source Count**, **Unique Customer Accounts**, **Estimated Recurring Impact**, and **Contradictory Evidence**.

## 3. Model Interviewing (AI Feasibility Discovery)

Before writing user stories or backend schemas for an LLM/agent capability:
1. Sample 25–30 **messy real inputs** (ambiguous requests, multilingual text, policy edge cases, hostile inputs).
2. Run candidate prompt/model prototypes against a plain-text rubric covering: Task Completion, Factual Grounding, Policy Refusal Accuracy, and Latency/Cost per turn.
3. Measure user **Error Tolerance**:
   - Low-stakes draft assist (email reply): users tolerate ~15% minor edits.
   - Medium-stakes classification/routing: users require $\ge 90\%$ precision with one-click undo.
   - High-stakes financial/compliance/access: require $\ge 99\%$ deterministic verification or mandatory Human-in-the-Loop (HITL) gate.

## 4. Assumption Risk Formula & Kill-Early Thresholds

Score every assumption backing an Opportunity Solution Tree node:
$$\text{Risk Score} = \text{Impact} \times (6 - \text{Confidence})$$

- **Impact (1–5)**: `5` = complete initiative failure if false; `1` = cosmetic tweak.
- **Confidence (1–5)**: `5` = controlled experiment / production telemetry; `3` = consistent interview + workflow audit; `1` = stakeholder hunch.
- **Mandatory Policy Gate**:
  - Score `15–25` (`High / Critical`): **Blocking**. Cannot enter Sprint Backlog (`manage-product-backlog`) without a passing validation experiment.
  - Score `8–14` (`Moderate`): Validate concurrently via rapid prototype or spike.
  - Score `1–7` (`Low`): Monitor via post-launch telemetry.

## 5. Kill-Early Decision Record Schema

When an experiment triggers pre-committed Kill Criteria:
1. Archive the hypothesis with date, metric observed vs threshold expected, and root cause (Wrong Problem / Insufficient Value / Unviable $CPVO$ / Feasibility Ceiling).
2. Reallocate engineering capacity immediately rather than lowering success bars post-hoc.
3. Feed negative findings back into the Opportunity Solution Tree so future sprints do not re-test debunked assumptions.
