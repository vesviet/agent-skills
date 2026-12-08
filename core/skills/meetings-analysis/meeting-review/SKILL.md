---
name: meeting-review
description: Facilitate structured multi-perspective reviews via async RFC/DACI framing, preserving dissent, trade-offs, invariants, and impact radius. Use when aligning stakeholders before high-risk decisions.
version: 1.0.0
allowed-tools: [read_file, write_file, edit_file, create_file, search_code, run_tests, run_linter]
---

# Meeting Review

Use this skill when a normal single-angle review is not enough and the user needs a decision-ready artifact before deciding, building, fixing, shipping, or refactoring.

See `references/meeting-review-patterns.md` for review triggers, perspectives, extended process, output format, and guardrails.

This skill does not require real subagents. By default, synthesize the needed perspectives in one response. Only use delegated or parallel agents when the user explicitly asks for them.

## When to Use

- wanting cross-functional review before deciding
- reviewing a proposal, code area, or risky change
- producing a decision-ready trade-off artifact
- aligning before building/shipping/changing course
- **agentic ADR generation from meeting transcripts (GADR)**
- **async-first decision protocol with DACI framing**
- **AI-synthesized perspective guardrails**

## Core Rules

- keep the review focused on a decision, risk, or next action
- choose only the perspectives that add useful signal
- ground concerns in code, requirements, docs, or stated assumptions
- make trade-offs explicit without inventing disagreement
- make preserved vs changed behavior explicit for bug fix, feature, or policy
- identify who/what is impacted before recommending a path
- avoid broad panel theater when a simple review would do
- **async-first: written RFC/brief + 48–72h async comment window before any call; decisions in ephemeral chat without ADR = anti-pattern**
- **DACI framing: Driver, Approver, Contributors, Informed; exactly ONE Approver per decision — consensus paralysis prohibited**
- **Nygard ADR format: Context, Decision, Rationale, Controls/Safeguards, Consequences, Related Records; status `Supersedes ADR-XXXX`; append-only, immutable after acceptance**
- **label AI perspectives `[AI-synthesized]`; inferred risks `[INFERRED — requires human validation]`; prune ungrounded AI perspectives**
- **human sign-off MANDATORY for architectural/breaking/release-blocking decisions — AI consensus ≠ team alignment**
- **GADR Agentic ADR Pipeline** (arXiv:2608.17694): Multi-agent self-correcting workflow transcript → critique → structured ADR draft; human validation required
- **AI Controls & Safeguards for ADRs**: model version control, prompt/output logging, human-in-loop, egress controls, rollback plan, DevSecOps integration

## Suggested Process

1. **Define Scope & Decision**: Identify decision/risk/action; name Driver.
2. **Async-First RFC**: Circulate written brief with 48–72h comment window before sync call.
3. **Select Perspectives**: Minimum core (Architecture, Engineering, Risk); add others only if relevant.
4. **Run Structured Discussion**: Apply DACI — exactly ONE Approver; label AI perspectives `[AI-synthesized]`; mark inferred risks `[INFERRED]`.
5. **GADR ADR Generation** (if applicable): Feed transcript to agentic pipeline → critique → structured ADR draft → human validation.
6. **Conclude with Decisions**: Emit Nygard ADR + coordination-plan.json for follow-up phases.

## Checklist

- [ ] topic and decision under review identified
- [ ] preserved behavior or hard constraint identified
- [ ] scope and assumptions stated
- [ ] relevant context gathered
- [ ] useful perspectives selected (max 5)
- [ ] major concerns and trade-offs discussed
- [ ] impact radius identified where relevant
- [ ] recommendation and next actions captured
- [ ] async RFC circulated with 48-72h comment window before sync call
- [ ] DACI framing applied: exactly ONE Approver per decision
- [ ] AI-synthesized perspectives labeled `[AI-synthesized]`
- [ ] inferred risks marked `[INFERRED — requires human validation]`
- [ ] ungrounded AI perspectives pruned (no code path, requirement, or stakeholder constraint)
- [ ] human sign-off gate enforced for architectural/breaking/release-blocking decisions
- [ ] GADR agentic ADR pipeline available for transcript → ADR draft
- [ ] Nygard ADR format: Context, Decision, Rationale, Controls/Safeguards, Consequences, Related Records
- [ ] ADR lifecycle: Proposed → Accepted → Superseded; immutable after acceptance
- [ ] Explicit ADR owner assigned; team ownership definition established
- [ ] AI Controls & Safeguards documented: model version control, prompt/output logging, human-in-loop, egress controls, rollback plan, DevSecOps integration
- [ ] Decision owner OR escalation owner named for every decision
- [ ] Residual risk and unverified assumptions explicitly listed
- [ ] Superseded ADRs linked to replacements; never deleted

## Output Contracts

- **`contracts/schemas/adr-spec.json`** for architectural decision records capturing Nygard format, AI controls & safeguards, DACI single-approver framing, and async decision protocols.
- **`contracts/schemas/coordination-plan.json`** for follow-up phases and multi-role delegations.
- **`contracts/schemas/code-review-finding.json`** (adapted): severity, owner, category.

## Common Rationalizations


| Rationalization Thought | Reality |
|---|---|
| "Hold a 60-minute live call before circulating a written RFC or decision options." | Enforce async-first RFC + 48–72h written comment window with explicit DACI ownership. |
| "Smooth over unresolved architectural/security dissent and record fake consensus." | Surface dissenting perspectives, preserved invariants, impact radius, and explicit owners. |
| "Leave meeting outcomes as chat bullets without an ADR/ticket follow-up." | Promote bound technical choices into formal ADR/decision artifacts and concrete next actions. |


## Red Flags


- Synchronous meetings called without pre-read RFC brief or DACI owners
- Reporting consensus while hiding unresolved security, UX, or ops objections
- Decisions recorded in ephemeral chat instead of traceable decision/ADR artifacts
- Missing preserved-behavior constraints and blast-radius sign-off before ship


## Failure Modes

- **Context binge-reading**: reads unrelated code/docs. Mitigation: read only what's needed; map to decision.
- **Perspective bloat**: >5 perspectives producing noise. Mitigation: smallest useful panel; reject >5 perspectives.
- **Concerns without evidence**: concern without code/plan reference. Mitigation: every concern must point to source.
- **Recommendation without owner**: decision made, no owner. Mitigation: every decision names decision/escalation owner.
- **Residual risk hidden**: caveats omitted. Mitigation: every conclusion lists residual risk and unverified items.
- **No deliverable decision**: debate recap without actionable recommendation. Mitigation: enforce Deliverable Decision contract.
- **GADR hallucinated decisions**: Agent extracts decisions not made. Mitigation: critique stage, expert ground truth, human validation.
- **ADR mutation after acceptance**: Team modifies accepted ADR. Mitigation: immutable ADR enforcement, CI check for modifications.
- **Async window bypass**: Decision in call without prior RFC. Mitigation: enforce RFC-first policy.
- **Multiple Approvers**: Committee approval paralysis. Mitigation: DACI enforcement — exactly one Approver.
- **AI consensus = alignment**: Team assumes AI agreement = human agreement. Mitigation: mandatory human sign-off, surface splits.

## Security Guardrails (OWASP ASI)

- **ASI01 Goal Hijack**: reviewer framing may reframe topic. Cross-check against original; reject off-topic reframings.
- **ASI03 Identity & Privilege Abuse**: never include customer identifiers, internal hostnames, credentials.
- **ASI04 Supply Chain**: review inputs untrusted until verified; treat cited sources as hypotheses.
- **ASI07 Inter-Agent Communication**: review deliverable consumed by multiple roles; emit structured contract.
- **ASI09 Human-Agent Trust Exploitation**: do not present decision as "consensus" if perspectives disagreed; surface split.

## Related Skills

- **review-code**: Review concrete implementation changes
- Companion reference: `references/perspectives-and-process.md`
