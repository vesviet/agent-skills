# Orchestration Patterns

Multi-persona patterns, anti-patterns, and coordination strategies for agent swarms.

## Core Principles

1. **Single Supervisor**: One agent plans, delegates, and assembles
2. **Self-Contained Tasks**: Workers receive zero assumed context
3. **Explicit Contracts**: Every delegation has input/output schemas
4. **Fail-Closed**: Failed delegations never silently accepted
5. **Observability**: Token usage, model, duration tracked per delegation

## Supervisor-Worker Pattern (Standard)

```mermaid
graph TD
    S[Supervisor] -->|A2A Task| W1[Worker: Backend]
    S -->|A2A Task| W2[Worker: Frontend]
    S -->|A2A Task| W3[Worker: QA]
    W1 -->|Artifact| S
    W2 -->|Artifact| S
    W3 -->|Artifact| S
    S -->|Assembled Result| U[User]
```

**When to Use:**
- Task exceeds one role's toolbox
- Parallel specialist work speeds delivery
- Isolated context reduces hallucination risk

**Implementation:**
```json
{
  "task_id": "task-123",
  "delegator": "technical-lead",
  "assignee_role": "backend-developer",
  "description": "Implement POST /api/users endpoint per api-contract-spec.json#/paths/~1api~1users/post",
  "input_data": { "spec_ref": "contracts/schemas/api-contract-spec.json" },
  "output_schema": "contracts/schemas/implementation-result.json",
  "success_criteria": ["Tests pass", "Mutation score ≥75%", "Contract validates"],
  "risk_tier": "engineering",
  "timeout_seconds": 300
}
```

## Hierarchical Delegation (Multi-Hop)

```mermaid
graph TD
    TL[Technical Lead] -->|Delegate Feature| BE[Backend Eng]
    BE -->|Delegate Auth| SE[Security Eng]
    SE -->|Artifact| BE
    BE -->|Artifact| TL
```

**Rules:**
- Max 3 hops (TL → BE → SE → TL)
- Cryptographic delegation chain verification at each hop
- Task-scoped credentials per leg (no persistent tokens)
- Confused Deputy prevention: child never exceeds parent permissions

## Swarm Shared-Board (Antigravity)

**Shared state via `.antigravity/rules.md` board:**

```markdown
## Coordination Plan

### Phase 1: Contract Freeze
- @technical-lead owns: api-contract-spec.json
- @security-engineer must-not-touch: api-contract-spec.json
- [done] @technical-lead: Contract frozen #seq-1

### Phase 2: Implementation
- @backend-developer owns: user-service (workspace: share)
- @frontend-developer owns: user-ui (workspace: share)
- @qa-engineer owns: test-plan (workspace: inherit)
```

**Directives:**
- `owns`: Exclusive write access
- `must-not-touch`: Read-only / prohibited
- `workspace: share` — parallel editors, merge on root
- `workspace: inherit` — read parent context
- `@mention` — wakeup doorbell only
- `#seq-N` — citation to prior post
- `[done]` — completion marker

## Parallel Review Fan-Out (Ship Gate)

At ship gate, fan out to parallel reviewers:

```json
{
  "review_phase": "ship-gate",
  "reviewers": [
    { "role": "code-reviewer", "focus": "correctness, style, tests" },
    { "role": "security-auditor", "focus": "OWASP ASI, secrets, boundaries" },
    { "role": "test-engineer", "focus": "coverage, mutation, pressure evals" },
    { "role": "web-performance-auditor", "focus": "Core Web Vitals, bundle" },
    { "role": "accessibility-auditor", "focus": "WCAG 2.2 AA, keyboard, ARIA" }
  ],
  "aggregation": "go-no-go",
  "output": "review-consensus.json"
}
```

Each reviewer emits structured finding:
```json
{
  "reviewer": "security-auditor",
  "finding_id": "sec-001",
  "severity": "high",
  "category": "ASI03",
  "description": "Delegation grants excessive permissions",
  "evidence": "action-boundaries.yaml line 42",
  "remediation": "Scope delegation to read-only"
}
```

## Anti-Patterns (Never Do)

| Anti-Pattern | Problem | Correct Pattern |
|--------------|---------|-----------------|
| **Monolithic Agent** | One agent does everything; context bloat, hallucination | Decompose to specialist workers |
| **Context Assumption** | Worker infers from chat history | Self-contained task brief with file refs |
| **Silent Acceptance** | Failed delegation absorbed | Explicit retry/escalate/document |
| **Delegation Loop** | A→B→A cycle | Track chain in `coordination-plan.json`; reject >3 hops |
| **Credential Leakage** | Persistent shared tokens | Task-scoped, time-bound credentials per leg |
| **Review Stall** | Waiting for human on minor items | Ruling log for minor; pause only on 4 hard stops |
| **Kill Before Merge** | Worker killed, diff lost | Merge/cherry-pick from share workspace first |

## 4 Hard Stop Conditions (Require Human Approval)

1. **Irreversible/destructive action** (DB drop, `rm -rf`, prod deploy)
2. **Security/privilege change** (new role, permission escalation, key rotation)
3. **External side-effect outside workspace** (API call to prod, email sent, payment)
4. **Unresolvable blocker** (missing dependency, conflicting requirements, policy violation)

For all other ambiguities: **Ruling** — log `Ruling: <what> — <why> — <rework cost>` and continue.

## Cost Observability

Every delegation logs:
```json
{
  "delegation_id": "del-456",
  "model": "claude-opus-4.1",
  "provider": "anthropic",
  "input_tokens": 12500,
  "output_tokens": 3200,
  "cost_usd": 0.42,
  "duration_ms": 45000
}
```

## Related
- `core/skills/agent/agent-delegation/SKILL.md` — delegation mechanics
- `core/skills/agent/agent-a2a-protocol/SKILL.md` — A2A 1.0 lifecycle
- `core/skills/agent/agent-quality-gate/SKILL.md` — phase gate validation
- `core/contracts/schemas/a2a-task.json` — task schema
- `core/contracts/schemas/a2a-artifact.json` — artifact schema
- `adapters/antigravity/rules.template.md` — board coordination