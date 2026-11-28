# AI Billing Dispute Triage Assistant - Product Brief (Worked Example)

## Objective
- **User or business goal**: Reduce Tier-2 billing escalation median resolution time from 18h to <= 4h by pre-classifying incoming disputes and drafting policy-grounded evidence packets.
- **Success metric**: Percentage of billing disputes routed cleanly with zero SLA breach (`>= 92%`), verified override rate (`<= 12%`), and $CPVO <= \$0.18$/ticket. (Vanity metric excluded: "AI chat message volume").
- **Preserved behavior**: Existing manual VIP escalation SLA and immutable financial ledger posting approvals must remain 100% unchanged.

## Scope
- **In scope**: Automated dispute intent classification, invoice discrepancy summary draft, confidence-gated routing.
- **Out of scope (Non-Goals)**:
  1. Autonomous refund issuance or ledger adjustments (prohibited — human approval required).
  2. Multi-currency FX hedge disputes.
  3. Outbound customer emails sent without agent click-to-send confirmation.
- **Assumptions**: Invoice line-item DB queries stay under 150ms p95 (`ASM-01`, validated).
- **Affected users, roles, or journeys**: Billing Support Specialists, Finance Ops Reviewers, B2B Account Admins.

## AI Governance & EDD Specification
- **EU AI Act Risk Tier**: Limited-Risk (Article 50 disclosure mandatory) with financial-impact HITL boundary.
- **Probabilistic Acceptance**: Precision `>= 0.92`, recall `>= 0.88`, hallucinated policy citation `< 0.5%` across `150` Golden Eval cases.
- **Article 50 Transparency**: `<AIDisclosureBanner>` and internal audit watermark on every AI-generated dispute draft.
- **Deterministic Fail-Closed Fallback**: If confidence `< 0.85`, amount `> $500`, or LLM latency `> 2500ms`, bypass AI draft and route raw ticket directly to Billing Queue.

## Acceptance
- **Success criteria**: Billing Specialists verify and send pre-drafted responses with `<= 12%` major edits.
- **Negative / exception cases**: Prompt-injection strings in customer dispute descriptions never trigger refund tool calls or expose internal system prompts.
- **Release / rollback acceptance**: Feature flag kill-switch reverts 100% traffic to deterministic keyword routing in `< 30s`.

## Trade-Offs
- **Options considered**: (A) Autonomous low-dollar refunds vs (B) Read-only evidence drafting + HITL approval.
- **Recommended path**: Option B — eliminates financial loss blast radius and EU High-Risk escalation while capturing ~80% handling time reduction.
- **What gives way first**: Multi-language dispute drafting drops first if latency exceeds `2500ms` budget.

## Handoff
- **Risks & Known Caveats**: Seasonal Q4 tax-exemption edge cases may raise override rate initially (`> 12%`); expand Golden Dataset weekly during first 4 weeks.
- **Open questions**: Finance Compliance sign-off on 90-day prompt/output audit retention window.
- **Next owner**: `product-owner` & `business-analyst` (twin `contracts/schemas/solution-brief.json` emitted alongside this brief).
