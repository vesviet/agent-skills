## Project Manager Review Checklist

This reference checklist provides operational delivery coordination, multi-agent capacity planning, FinOps spend governance, and regulatory milestone verification criteria for project management to meet SOTA 2026–2027 standards. It establishes non-negotiable verification gates across probabilistic delivery estimation, multi-agent DAG governance, token budget envelopes, Specification-Driven Development (SDD) enforcement, review queue dwell-time management, commit provenance tracking, and rollback readiness.

### 1. Probabilistic Delivery Estimation & Monte Carlo Modeling (`PROBABILISTIC-ESTIMATION LOCK`)
- **Statistical Confidence Percentiles (P85 Target)**:
  - delivery milestones involving AI-assisted development or stochastic agentic workflows avoid brittle single-point date commitments
  - forecast from supplied three-point estimates by default; use Git/CI or agent telemetry only where a connected pipeline exists, and record the input provenance and model assumptions
  - schedules model statistical delivery distributions using Monte Carlo simulation (default example: $N=10,000$ iterations) reporting $P_{50}/P_{85}/P_{95}$ confidence envelopes; iteration count is configurable:
    $$P_{85} = \text{Quantile}_{0.85}\left(\sum_{i=1}^M T_{\text{task}, i}\right)$$
  - three-point PERT estimations calculated per work stream:
    $$\mu = \frac{O + 4M + P}{6}, \quad \sigma = \frac{P - O}{6}$$
    where $O$ is optimistic duration, $M$ is most likely duration, and $P$ is pessimistic duration
- **Buffer & Variance Contingency**:
  - explicit schedule buffers inserted between dependent phases to absorb model regression debugging and evaluation cycles; the 20% contingency below is a configurable default example, not a universal constant
  - critical milestones carry a default 20% variance contingency buffer before committing delivery dates to external stakeholders; record the configured buffer, owner, measurement basis (e.g., recent forecast error), and fallback when variance data is unavailable

### 2. Multi-Agent DAG Capacity & Orchestration Governance (`AGENT-CAPACITY LOCK` / `DAG-CYCLE-DETECTION-LOCK`)
- **Kahn's Algorithm Cycle Detection ($O(V+E)$)**:
  - all multi-agent task execution plans represented as formal Directed Acyclic Graphs (DAGs) using Kahn's algorithm or DFS cycle detection; cyclic dependencies ($A \rightarrow B \rightarrow A$) must fail-closed at plan validation before task dispatch
  - parallel execution branches enforce workspace and write-scope isolation; no two concurrent agents may possess write access to identical files or partitions. `forecast_delivery.py` checks overlapping `write_scope` globs for unordered tasks (case-sensitive, portable relative globs; no symlink/`.gitignore` awareness) and rejects duplicates, malformed tasks, and invalid dependency types; where scopes are omitted or those factors apply, record a manual isolation check with owner and fallback
- **Blended Human-Agent Capacity Planning**:
  - sprint and release plans account for concurrent agent workload capacity, LLM provider rate limits (TPM / RPM), and token quotas alongside human engineering bandwidth
  - agent delegation graphs reviewed to ensure critical paths do not bottleneck on single rate-limited models or unavailable specialized agents

### 3. Topological Phase Ordering & Workspace Partition Isolation (`PARALLEL-PHASE-ISOLATION-LOCK`)
- **Topological Phase Progression**:
  - downstream execution phases must never initiate until all prerequisite predecessor outputs validate successfully against declared JSON schema contracts:
    ```json
    // POSITIVE: Topological Phase Scheduling in coordination-plan.json
    {
      "phase_id": "phase-2-implementation",
      "prerequisite_phases": ["phase-1-architecture-spec"],
      "prerequisite_artifacts": ["contracts/schemas/technical-delivery-plan.json"],
      "parallel_tasks": [
        {
          "task_id": "task-2a-backend",
          "assigned_role": "backend-developer",
          "write_scope": "internal/service/**"
        },
        {
          "task_id": "task-2b-frontend",
          "assigned_role": "frontend-developer",
          "write_scope": "web/src/**"
        }
      ]
    }
    ```
  - parallel tasks with conflicting write scopes (`write_scope` overlapping on identical directories or files) are rejected at planning time by the forecast tool when scopes are declared as portable relative globs
  - the executable `coordination-plan.json` graph is authored and published by Agent Coordinator; PM provides plan inputs and reviews write-scope isolation rather than owning the A2A graph

### 4. Token FinOps, Cost Allocation & Spend Governance (`TOKEN-FINOPS LOCK`)
- **Exponential Burn Rate Monitoring & Circuit Breakers**:
  - every automated agent phase defines an explicit financial ceiling (maximum allowable dollar spend per feature or task); numeric thresholds are configurable defaults, not automatic authorization

  - token burn velocity may be tracked continuously ($B(t) = B_0 \cdot e^{kt}$) where billing telemetry exists; default advisory alerts trigger at 60% and 75% of budget allocation, and halt execution at the configured 100% requiring human re-scoping
  - record the measurement source (provider billing, gateway ledger, or trace aggregation), named owner, and manual checkpoint fallback; prompt cache efficiency has a default target of >60% with provider-reported cache reads or a documented billing-split estimate when cache metrics are unavailable
- **PromQL Operational Spend Alerts** (example when Prometheus billing telemetry is connected):
  ```promql
  # Alert if project token burn velocity exceeds safety baseline
  rate(llm_project_tokens_total[1h]) > 100000
  
  # Trip circuit breaker if cumulative spend reaches 75% of budget
  (project_token_spend_usd / project_budget_usd) > 0.75
  ```

### 5. Specification-Driven Development (SDD) & Code Churn Defense (`AI-DEBT & SPECIFICATION LOCK`)
- **Contract-First Engineering Gates**:
  - engineering tasks must possess approved specification contracts (`contracts/schemas/technical-delivery-plan.json`, `feature-ticket.json`, or architecture ADR) before implementation begins; "prompt-and-pray" implementation without verified contracts rejected
- **GIST Technical Debt Ceilings**:
  - monitor Generated, Implicit, Systemic, and Tacit (GIST) code debt in repositories
  - default 14-day code churn ceiling (configurable) measured as:
    $$\text{Churn}_{14d} = \frac{\text{Lines Deleted}}{\text{Lines Added} + \text{Lines Deleted}} \times 100\% \le 8\%$$
  - default AST code duplication ceiling (configurable) measured as:
    $$\text{Duplication}_{\text{AST}} = \frac{\text{Cloned Tokens}}{\text{Total Tokens}} \times 100\% \le 15\%$$
  - record measurement method/source (Git diff numstat + clone/AST-token detector), window, and named owner; exceeding configured ceilings triggers a halt-and-refactor review, with a scheduled manual review fallback when automated metrics are unavailable. No single churn trigger should be restated with a different percentage.

### 6. Reviewer Fatigue Mitigation & Approval Queue Dwell Time (`ANTI-FATIGUE & DWELL-TIME LOCK`)
- **Approval Optimization**:
  - human approval gates placed on high-impact, risky, or irreversible actions per `action-boundaries.yaml`; low-risk read-only steps run without gates to prevent reviewer burnout
- **Dwell-Time SLA Tracking**:
  - human review queue dwell time tracked against a configurable median target (default example 4 hours) measured from approval-request created to first human action; review bottlenecks exceeding the configured threshold are escalated to prevent stalling downstream execution graphs:
    $$\text{DwellTime}_{\text{median}} \le 4.0\text{ hours (default)}$$
  - record measurement source (ticket state-transition timestamps), named owner, and manual queue-review fallback when analytics telemetry is unavailable

### 7. Commit Provenance Tracking & Regulatory Governance (`COMMIT-PROVENANCE LOCK`)
- **Git Commit Provenance Tagging**:
  - commits generated by AI agents must record machine-readable provenance metadata in commit trailers:
    ```git
    commit 9b1deb4d3b7d4bad9bdd2b0d7b3dcb6d
    Author: Autonomous Implementer <agent@internal>
    Date:   2026-10-17 07:00:00 +0000

        feat: implement atomic lua inventory fencing

        Co-authored-by: AgentCoordinator <coordinator@internal>
        X-Agent-Model: anthropic/claude-sonnet-4-6
        X-Agent-Task-ID: 4b7b2521-7f8e-4a88-8254-8e1f592e3894
    ```
- **Regulatory Timeline Compliance (`AI-COMPLIANCE LOCK`)**:
  - project plans track live EU AI Act milestones: August 2026 transparency (Article 50) and GPAI governance gates enforced prior to release; Annex III high-risk compliance scheduled against December 2027 deadlines

### 8. Critical Path Dependencies & Rollout Playbooks
- **Critical Path Method (CPM) Chain Identification**:
  - coordination plans compute the project Critical Path:
    $$\text{Total Duration} = \max_{p \in \text{Paths}} \sum_{i \in p} t_i$$
  - all external dependencies (APIs, shared services, DB migrations) committed with named owners before sprint freeze
- **Rollback Playbooks & Staging Windows**:
  - release schedules include dedicated staging verification windows and automated canary evaluation periods prior to full traffic cutover
  - comprehensive rollback playbooks with verified recovery time objectives (RTO $\le 15\text{min}$) documented for every release

### 9. Operational Incident & Stalled Agent Escalation Protocols
- **Heartbeat & Liveness Monitoring**:
  - automated subagent tasks monitored via `progress.md` heartbeat timestamps where runtime instrumentation exists; default 15-minute heartbeat alert and 30-minute stall escalation are configurable examples
  - absence of heartbeat updates for $> 15\text{min}$ (default) triggers a liveness alert; idling or circular looping tasks without forward progress for $> 30\text{min}$ (default) are cancelled through the runtime's task control when available and escalated to Project Manager
  - record heartbeat source/sampling interval and named owner; if heartbeat telemetry is unavailable, use a manual status check at the configured cadence and document the gap

### 10. Gate Review & Contract Conformance Verification Table
All numeric ceilings are configurable defaults; record the configured value, measurement source/owner and how a check is satisfied when telemetry is unavailable.

| Verification Gate | Target Invariant | Required Tool / Command | Pass Criteria |
| :--- | :--- | :--- | :--- |
| **Monte Carlo P85** | P85 estimate from supplied three-point inputs | `python3 core/skills/product/manage-project-delivery/scripts/forecast_delivery.py --input <plan.json>` | Plan validates; quantiles reported with input provenance |
| **DAG Cycle Check** | Acyclic task graph | forecast tool validation / coordination-plan schema check | No duplicates or cycles; topological sort succeeds |
| **Token Budget Cap** | Spend within configured envelope | Prometheus `project_token_spend_usd` when available | Alerts at 60/75%, halt at configured 100%; manual checkpoint if no telemetry |
| **GIST Debt Ceiling** | Churn default ≤8%, duplication default ≤15% | `jscpd src/ && git log --numstat` | Measurements recorded with source/window; review triggered at configured ceiling |
| **Dwell-Time SLA** | Dwell default ≤4h median | Review-queue analytics when available | Median dwell within configured target, or documented manual proxy |
| **Commit Lineage** | Trailers present where policy requires | `git log -n 5 --format="%(trailers)"` | Required provenance trailers valid |
| **Delivery Contract**| Valid `coordination-plan.json` (Coordinator-owned) | `python3 core/scripts/validate-contracts.py` | Schema validation passes; PM reviews plan inputs, not graph authorship |
| **Heartbeat SLA**   | Progress update default ≤15min where runtime supports it | Heartbeat check / manual progress report | No stale/hung subagents; manual status fallback documented |

All thresholds above are configurable defaults, not automatic authorization for destructive action. Record configured values, data source, measurement window, owner, and fallback when telemetry is unavailable.
