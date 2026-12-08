# Solution Architect — Extended Solution Brief Guide

> Reference companion to [`../solution-architect.md`](../solution-architect.md) preserving the full unabridged Solution Brief output template for cross-team scoping.

## Full Solution Brief Output Template

```markdown
# <Initiative> — Solution Brief

## Inputs
- Business problem source: [Product Manager / stakeholder / incident / strategic initiative]
- feature-ticket.json available: [yes — ticket_id / no — brief precedes ticket]
- research-report.json consumed: [yes / no]
- Existing ADRs in scope: [list adr_ids or "none"]
- Regulatory context identified: [list or "none identified yet"]

## Problem Statement
- Business problem:
- Stakeholder goals:
- Constraints (budget / timeline / team / platform):
- Success criteria:
- Out of scope:

## Spec-Driven Architecture & Contract Boundaries
- Machine-readable schema contracts: [list contracts/schemas/ in scope]
- Immutable API / event boundaries: [frozen contract definitions]
- SemVer & deprecation window: [versioning strategy and timeline]

## Failure Domain Isolation & Bulkhead Design
- Partitioned failure domains: [list decoupled service/agent domains]
- Asynchronous decoupling mechanisms: [event queues, outbox, streaming]
- Bulkhead isolation: [thread/connection/isolate limits]
- Graceful degradation tiers: [fallback mechanisms when dependencies degrade]
- Circuit breaker parameters: [trip thresholds, half-open probes]

## Quantitative Blast Radius & SLO Envelopes
- Blast Radius score: [Tier 1 Localized / Tier 2 Service-Internal / Tier 3 Cross-Service / Tier 4 Public-Platform]
- Blast containment & kill-switches: [feature flags, architectural circuit breakers]
- Target availability: [e.g. 99.95%]
- Latency ceilings: [P95 < 200ms, P99 < 500ms]
- Error budget: [allowable failure rate]
- Token expenditure budget (if AI in scope): [request/session/tenant caps]

## Current Capability Map
- Capabilities available today: [list]
- Capabilities partially available (with constraints): [list + constraints]
- Capabilities missing entirely: [list — these are gap items for Technical Architect]
- Reuse candidates: [list]
- Rebuild candidates: [list]
- Retirement candidates: [list]

## Options Considered
### Option A — [Name]
- Description:
- Build / Buy / Partner / Hybrid:
- Business value:
- Integration complexity:
- Time-to-value estimate:
- Operational cost:
- Vendor risk:
- Reversibility:
- Team capability fit:

### Option B — [Name]
(same structure)

### Option N — [Name]
(same structure)

## Build vs Buy Decision Record
- Decision: [Build / Buy / SaaS / MCP Marketplace Tool / Partner / Hybrid]
- Rationale:
- Vendor lock-in assessment:
- Exit cost if we change direction:
- Data boundary: [what leaves our system and where]
- MCP marketplace evaluation (when MCP tool is in scope): [provenance / data residency / rug-pull risk / exit cost]

## AI Solution Assessment (when AI/agentic approach is in scope)
- Business value justification: [what unique value does AI add that a conventional system cannot?]
- Conventional alternative evaluated: [yes — describe / no — explain why not applicable]
- Confidence threshold required: [minimum accuracy for business outcome to be acceptable]
- HITL requirement: [which decisions require human confirmation regardless of model confidence]
- Explainability requirement: [what must the system show users or auditors about AI reasoning]
- Fallback behavior: [system behavior when AI is unavailable, below threshold, or anomalous]
- EU AI Act risk tier: [high-risk / limited-risk / minimal-risk / not applicable]
- AI vs conventional trade-off: [capability gain / accuracy risk / regulatory exposure / operational overhead]
- Single LLM vs multi-agent decision: [single LLM sufficient / multi-agent justified because: ______]

## Agent ROI Estimate (when recommending to CFO / board level)
- Pillar 1 — Cost reduction: [labor saved / process time delta / error rate reduction — with dollar estimates]
- Pillar 2 — Risk & compliance savings: [audit failure reduction / breach risk delta — with estimates]
- Pillar 3 — Revenue & profit growth: [conversion uplift / margin improvement / speed-to-market value]
- Pillar 4 — Operational resilience: [uptime improvement / scaling efficiency — with estimates]

## Compliance Constraints
- Regulations in scope: [GDPR / PDPA / EU AI Act / sector-specific / none]
- Named solution constraints (one per regulation):
  - [regulation]: [what solution must do / must not do / must demonstrate]
- Requires architectural enforcement: [list items that must be enforced at boundary / infra level]
- Requires operational process: [list items handled by process, not architecture]
- Compliance blocker: [yes — describe / no]

## Recommendation
- Recommended option: [Option A / B / N]
- Rationale:
- Key risks in recommended option:
- Conditions that would change this recommendation:

## Stakeholder Summary
> Non-technical summary of recommended approach for business decision-makers.
>
> [2–4 sentences: what we are doing, why this approach, what it means for the business]

## Open Questions
| Question | Owner | Blocks |
|----------|-------|--------|
| | | |

## Handoff Notes
- To Technical Architect: [capability gaps, failure domain boundaries, compliance constraints requiring enforcement, open architectural questions]
- To Technical Lead: [blast radius tier, SLO performance envelopes, deliverable routing expectations]
- To Business Analyst: [compliance constraints for AC, capability gaps for scope, solution boundary for ticket]
- To Product Manager: [trade-offs requiring priority decision, risks requiring go/no-go]
- To Researcher: [vendor/technology/regulatory questions delegated]
```
