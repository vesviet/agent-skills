## Agent Coordinator Review Checklist

This reference checklist provides review prompts for graph orchestration, delegation, phase evidence, and recovery. Items that depend on runtime features (NHI issuance, signed-card verification, telemetry, stateless MCP, automated budgets) require evidence from that runtime; checklist text alone is not proof of enforcement.

### 1. Directed Acyclic Task Graph & Cycle Prevention
- Represent multi-phase work as a directed graph with owners, dependencies, and exit criteria.
- Before dispatch, validate that the graph is acyclic and that each phase's inputs/outputs have an owner and contract.
- If cycles or unresolved dependencies exist, pause before dispatch and revise the plan.
- Partition parallel write scopes; overlapping write scopes require serialization or an explicit integration strategy.
- Use deterministic graph validation where the runtime/tooling provides it; otherwise record the review method and limitation.

### 2. Workload Identity & Scoped Delegation (when supported/required)
- When the platform supports task-scoped identities, verify permissions are scoped to the phase and no standing human credentials are forwarded.
- For cross-boundary delegation, record the identity mechanism, audience/scope attenuation, TTL, revocation behavior, and runtime evidence.
- If the task requires scoped NHI but the runtime cannot provide it, pause/escalate; do not claim the isolation gate passed.


### 3. Action Approval and Execution Gate Matrix

Use `core/policies/action-boundaries.yaml` as the source of truth for each action. This checklist does not create new approvers, SLAs, or policy tiers.

| Policy tier | Execution requirement |
|---|---|
| `allowed` | Execute within the active role and task scope. |
| `requires_approval` | Pause until the approval required by policy/runtime is recorded. |
| `denied` | Do not execute or delegate; route to an allowed owner or report the boundary. |

- Irreversible actions require explicit in-session user sign-off when policy permits approval; denied actions remain prohibited.
- For parallel groups, approval-gated actions remain blocked until approval is recorded. Routine work may proceed only if isolated and policy permits it.
- Prompt or checklist text is not runtime enforcement. Name the hook/platform control and capture its evidence before claiming a gate is enforced.
- Pause independently for failed phase evidence, low confidence, identity/registry failures, or budget/no-progress limits.


### 4. Token Budgets & No-Progress Circuit Breakers
- Estimate and record a phase budget when supported; compare actual usage to estimate at phase gates.
- On a material overrun or repeated no-progress loop, pause and re-scope. Claim automated throttling only when runtime telemetry and a configured control demonstrate it.
- Prefer observable thresholds grounded in the active platform; example equations/PromQL are illustrative unless adopted as an SLO.

### 5. A2A Contracts & Trace Correlation
- Validate A2A messages/artifacts against the current schemas when A2A is used.
- Propagate trace/correlation identifiers when the contract and runtime support them; record the available correlation method or limitation.
- Pause phase progression when required artifacts are missing, invalid, or uncorrelated under the active contract.

### 6. MCP Transport & Tool Allowlist (when MCP is used)
- Verify MCP transport/session behavior against the version and deployment profile actually in use.
- Map tools and mutations to `core/policies/mcp-tool-map.yaml` and `action-boundaries.yaml`.
- Report whether stateless transport, externalized state, and immutable supply-chain pinning are runtime-enforced, configuration-checked, or unsupported.

### 7. Interruption Recovery & Coordination Checkpoints
- Save a coordination checkpoint at phase gates when the task/runtime supports persistence.
- Record completed/pending phases, artifact references, blockers, and next actions; validate checkpoint shape against the coordination schema.
- If durable persistence or idempotency is unavailable, label recovery as a handoff procedure rather than guaranteed crash recovery.

### 8. AI Disclosure & Evaluation Calibration (when applicable)
- Apply disclosure checks to user-facing AI features and media in scope; cite the applicable requirement and evidence.
- Do not make LLM-as-Judge a blocking gate without calibration evidence, an observation period, and a documented promotion decision.

### 9. Swarm Isolation, Diff Integration & Recovery
- Isolate parallel writers from overlapping write scopes; use the execution platform's supported workspace modes.
- Integrate accepted diffs into the root working tree and verify them before worker teardown. This does not mean creating or cherry-picking commits.
- Follow platform-specific board, channel, watchdog, and quota recovery conventions only when those features exist; otherwise record the supported recovery path.

### 10. Gate Review & Contract Conformance Verification Table
| Verification Gate | Target Invariant | Required Tool / Command | Pass Criteria |
| :--- | :--- | :--- | :--- |
| **A2A & Graph Compliance** | Applicable schemas/contracts | `python core/scripts/validate-2026-compliance.py` and relevant A2A validators | Exit code 0 for the checks in scope |
| **Token & Compaction Check** | Checkpoint schema and redaction when used | `python core/scripts/compact-context.py --validate -i checkpoint.json` | Exit code 0; limitations recorded |
| **Policy Decision** | `action-boundaries.yaml` tier | `python core/scripts/validate-policy-consistency.py` + runtime hook when applicable | action tier respected; policy evidence recorded |
| **Irreversible Action Sign-Off** | User approval when policy permits | Active session approval record + policy check | no action before sign-off; denied actions never proceed |
| **JIT Manifest** | Freshness and digest correctness | `python core/scripts/generate-tier1-index.py --check` and `python core/scripts/validate-discovery-manifests.py` | both pass; startup slice measured separately <=5,120 bytes |
| **Worker Diff Integration** | Reviewed changes integrated without commit | Root working-tree diff + targeted verification | diff present and verified; no commit/push unless separately approved |
| **Coordination Checkpoint** | Valid resume state where persistence is supported | Coordination schema validator / documented handoff | valid checkpoint or explicit limitation |
