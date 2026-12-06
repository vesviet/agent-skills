# Meeting Review - Extended Patterns & Procedures

> Companion reference for `core/skills/meetings-analysis/meeting-review/SKILL.md`

## Review Triggers

- architecture or design reviews
- large refactors
- risky implementation plans
- bug triage or bug-fix direction reviews
- feature scope or acceptance reviews
- release-readiness discussions
- technical debt prioritization
- cross-functional trade-off discussions
- **meeting transcription → ADR generation (GADR)**

## Review Perspectives

Core: Architecture, Engineering, Risk. Optional: Product, QA, Operations, Data, UX. See `references/perspectives-and-process.md`.

## Extended Suggested Process

1. **Define Scope & Decision**: Identify decision/risk/action; name Driver.
2. **Async-First RFC**: Circulate written brief with 48–72h comment window before sync call.
3. **Select Perspectives**: Minimum core (Architecture, Engineering, Risk); add others only if relevant.
4. **Run Structured Discussion**: Apply DACI — exactly ONE Approver; label AI perspectives `[AI-synthesized]`; mark inferred risks `[INFERRED]`.
5. **GADR ADR Generation** (if applicable): Feed transcript to agentic pipeline → critique → structured ADR draft → human validation.
6. **Conclude with Decisions**: Emit Nygard ADR + coordination-plan.json for follow-up phases.

## Output Format Reference

```markdown
# Meeting Review: <topic>

## Scope
- what is being reviewed
- work type (bug / feature / design / release / refactor)
- preserved behavior or constraint
- assumptions if any

## Panel
- Architecture
- Engineering
- Risk
- QA

## Discussion

### Problem 1: <title>
- Architecture: concern or support
- Engineering: implementation view
- Risk: failure mode or safety concern
- QA: validation impact
- Product / UX / Operations / Data: only if relevant
- Impact radius: users, systems, or teams affected
- Recommendation: concrete next step

### Problem 2: <title>
- ...

## Decision
- Recommended path:
- Why this path:
- What stays stable:
- What changes:
- Decision owner or escalation owner:

## ADR (if architectural/breaking/release-blocking)
- Context:
- Decision:
- Rationale:
- Controls & Safeguards: (model version control, prompt/output logging, human-in-loop, egress controls, rollback plan, DevSecOps integration)
- Consequences:
- Related Records:
- Status: Proposed | Accepted | Supersedes ADR-XXXX

## Risks
- strongest reasons to proceed
- strongest reasons to change course
- residual risk or unverified assumptions

## Next Actions
1. action
2. action
3. action
```

## Guardrails

- do not invent disagreement when none exists
- do not simulate fake certainty when evidence is weak
- do not use broad panel theater when simple review would do
- do not let discussion drift from decision or action
- do not end with "it depends" unless missing decision owner/evidence stated
- do not recommend change without naming impact radius when broader than one file/team
- **do not proceed without async RFC + 48-72h comment window**
- **do not allow multiple Approvers — exactly ONE per decision**
- **do not present AI consensus as team alignment — human sign-off mandatory**
- **do not include ungrounded AI perspectives — prune if not tied to code/requirement/stakeholder**

## Related

- `core/skills/repo-ops/review-code/SKILL.md` — Review concrete implementation changes
- `references/perspectives-and-process.md`