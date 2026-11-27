## Technical Lead Review Checklist

This reference checklist provides detailed evaluation criteria for delivery planning, technical execution governance, and release gating to meet 2027 Agentic SWE standards.

### 1. Spec-Driven Breakdown
- **1:1 Contract Mapping**: Every implementation slice maps directly to an immutable contract specification (`api-contract-spec.json`, `feature-ticket.json`, or `schema-migration.json`).
- **Contract Freezing Gate**: Implementation is blocked until contract schemas and acceptance criteria are finalized and locked; no slice begins under fluid interface definitions.
- **Atomic Slice Scoping**: Slices are sized for focused execution and review; each slice owns a single logical interface or behavioral boundary.
- **Explicit Dependency Graph**: Inter-slice dependencies and sequence constraints are declared with unambiguous preceding artifacts required before execution.
- **Contract Conformance Oracles**: Every slice defines explicit contract validation steps ensuring that emitted artifacts conform strictly to the declared schemas.

### 2. Failure Domain Enforcement
- **Boundary Containment**: Slices strictly respect architectural failure domains; no slice introduces hidden synchronous coupling across isolated domain boundaries.
- **Bulkhead Preservation**: Execution logic preserves local thread pools, database connection budgets, and isolate boundaries without cross-domain leakage.
- **Asynchronous Decoupling**: Inter-domain mutations are implemented via idempotent asynchronous events or background jobs rather than blocking synchronous HTTP calls.
- **Fallback Verification**: Fallback and degradation paths specified in the architecture are verified as functional within each slice before merging.
- **State Mutation Quarantine**: Irreversible state changes are isolated and gated behind two-phase commit or transactional outbox patterns.

### 3. Blast Radius Assessment Matrix
- **Standardized Tier Evaluation**: Every slice in `technical-delivery-plan.json` evaluates its blast radius tier:
  - **Tier 1 (Localized)**: Purely internal logic or private utilities; zero external consumer impact; instant rollback without side effects.
  - **Tier 2 (Service-Internal)**: Internal API or service behavior change; confined to single service boundaries; rollback time < 5 minutes.
  - **Tier 3 (Cross-Service)**: Public or shared API, database schema migration, or event payload evolution; requires phased canary deployment and active telemetry monitoring.
  - **Tier 4 (Public / Core Infrastructure)**: Auth/authz, payments, tenant boundaries, or core routing; requires dual-review, canary ramp, automated circuit-breakers, and emergency kill-switch.
- **User Population & Blast Containment**: Proportion of user base exposed during initial canary rollout is explicitly capped (e.g., 1% -> 5% -> 25% -> 100%).
- **Automated Rollback Triggers**: Metric thresholds (e.g., error rate > 0.5%, P99 latency > 2× baseline, alert firing) are wired to trigger automated rollback without human intervention.
- **Kill-Switch Verification**: Feature flags and kill-switches are verified in staging before production canary rollout.

### 4. SLO Budget Gates & CI/CD Performance Verification
- **Architectural SLO Translation**: Architectural SLOs are translated into actionable, measurable CI/CD performance budgets per slice:
  - **API Latency Budgets**: Synthetic endpoint latency tests enforce P95 and P99 ceilings in staging pipelines.
  - **Database Query Budgets**: Query count assertions fail builds if N+1 queries or unindexed table scans occur.
  - **Core Web Vitals Budgets**: Frontend slices enforce INP (<200ms), LCP (<2.5s), and CLS (<0.1) budgets in CI.
  - **Resource Consumption Ceilings**: CPU, memory, and token limits per request are benchmarked against slice budgets.
- **Release-Blocking Gates**: Breaches of performance or latency budgets are treated as release blockers, not deferred optimization tickets.

### 5. AI Oversight, Trust Zones & Comprehension Debt Governance
- **Trust Zone Classification**: Every slice is assigned to an explicit trust zone:
  - **Restricted**: Auth, encryption, payment, data isolation, and security-critical paths; mandatory deep-dive human review; no autonomous agent merges.
  - **Standard**: Business logic, API endpoints, UI state machines; intent and assumption review; automated guardrail enforcement.
  - **Low-risk**: Scaffolding, boilerplate, non-critical utilities; standard automated lint and test validation.
- **Comprehension Debt Management**:
  - Developers must be able to explain the logic, invariants, and edge-case handling of all committed code.
  - AI-generated code without verified understanding is logged as comprehension debt in the Debt Register.
  - Restricted-zone comprehension debt is P0 and must be resolved within the current sprint.
- **Anti Vibe-Slop Verification**: Active screening for code that compiles and passes superficial tests but contains latent logic flaws or hallucinated boundaries.

### 6. Definition of Ready (DoR) & Progressive Delivery Gates
- **DoR Checklist Verification**:
  - Contracts locked and schema valid (`api-contract-spec.json`, `feature-ticket.json`).
  - Failure domain and bulkhead boundaries verified.
  - Blast radius tier and rollback trigger criteria defined.
  - Ephemeral execution sandboxes prepared for test execution.
- **Progressive Delivery Execution**:
  - Feature flag defined with an ISO 8601 cleanup target date.
  - Canary audience and rollout schedule documented.
  - Observability signals (metrics, logs, traces) active before traffic ramp begins.


### 7. Debt Servicing, SBOM Hygiene & Delivery Readiness Oracles
- **Sprint Technical Debt Budget Formula**: Enforce $B_{\text{debt}} = \frac{\text{Capacity}_{\text{debt}}}{\text{Capacity}_{\text{total}}} \ge 0.15\text{--}0.20$ in every sprint delivery plan across technical, cognitive, intent, and comprehension debt categories.
- **Supply-Chain & AI Dependency Audit**:
  - Verify every AI-introduced package import against live lockfiles and official registries to block typo-squatting and hallucinated packages (OWASP ASI04).
  - Verify SBOM and SCA results show zero unwaived Critical/High CVEs with reachable call paths.
- **Feature Flag Expiration Hygiene**:
  - Confirm every Tier 2+ rollout flag specifies an explicit owner role and ISO 8601 `cleanup_target_date` (`<= 90` days post-GA).
  - Reject permanent or undocumented flags in `technical-delivery-plan.json`.
- **Progressive Delivery Canary & PromQL Verification**:
```promql
# Canary vs Baseline P99 latency ratio and 5xx abort trigger
(
  histogram_quantile(0.99, sum(rate(http_request_duration_seconds_bucket{track="canary"}[5m])) by (le))
  / histogram_quantile(0.99, sum(rate(http_request_duration_seconds_bucket{track="stable"}[5m])) by (le))
) > 2.0
or
(sum(rate(http_requests_total{track="canary",status=~"5.."}[5m])) / (sum(rate(http_requests_total{track="canary"}[5m])) > 0)) > 0.005
```
- **Multi-Role Convergence & Contract Sign-Off**:
  - Reconcile all `implementation-result.json`, `code-review-finding.json`, `test-report.json`, and `security-audit.json` artifacts against slice IDs.
  - Confirm zero unresolved Blocking review findings or failed SLO budgets before changing `readiness_status` to `ready`.
  - Document skipped checks, blast radius tier, and rollback verification explicitly for Operations and Technical Writer handoff.
  - Confirm all slices pass `validate-contracts.py` schema checks with exit code 0.

Last updated: 2026-11-27

### 8. Definition of Ready (DoR), Slice Sizing & Escalation Matrix
- **Slice Independence & Verticality Gate**:
  - Verify every slice delivers a testable vertical increment (contract -> handler/UI -> migration -> verification) without leaving half-wired feature flags or dead database tables.
  - Reject slices touching $> 15$ unrelated modules unless split into sequential contract-first vertical steps.
- **Definition of Ready (DoR) Pre-Flight**:
  - [ ] Upstream `feature-ticket.json` acceptance criteria contain zero ambiguous edge behaviors or unowned failure paths.
  - [ ] Solution Brief & ADR constraints (`adr-spec.json`) resolved with zero active architecture boundary disputes.
  - [ ] Schema/API contract changes reviewed by both producer (`Backend Developer`) and consumer (`Frontend` / `Mobile`) before implementation starts.
  - [ ] Blast radius tier (Tier 1–4), trust zone (`Restricted` / `Standard` / `Low-risk`), and SLO budget gate verified present per slice.
  - [ ] Ephemeral test database branch / sandbox environment prerequisites verified ready so developers run Red-Green TDD without shared staging locks.
- **Escalation Triggers for Cross-Role Blockers**:
  - Escalate immediately to **Technical Architect** when any slice proposes cross-domain synchronous RPC or shared-database access violating bulkheads.
  - Escalate immediately to **Security Engineer** when Restricted-zone slices touch cryptographic primitives, token rotation, or external egress permissions.
  - Escalate immediately to **Product Manager** / **Business Analyst** when discovered edge cases expose contradicting business pricing, tax, or compliance rules.
- **Release Readiness & Comprehension Debt Audit**:
  - Confirm at least one developer beyond the author (for Restricted slices, mandatory dual human reviewers) can walk through invariants, error handling, and rollback mechanics without "AI wrote it" deferrals.
  - Verify `technical-delivery-plan.json` validates clean exit code 0 against Draft 2020-12 schema alongside updated Debt Register sprint allocation ($\ge 15\text{--}20\%$).

Last updated: 2026-11-27

### 9. Technical Lead Handoff & Readiness Matrix
| Gate Category | Authoritative Contract / Check | Blocking Criterion | Escalation Path |
| :--- | :--- | :--- | :--- |
| Contract Lock | `api-contract-spec.json` / `feature-ticket.json` | Schema-valid before slice coding begins | Business Analyst / Backend |
| Failure Domains | `technical-delivery-plan.json` bulkheads | Zero synchronous cross-domain coupling | Technical Architect |
| Progressive Delivery | Feature flag + canary + rollback trigger | Flag carries ISO 8601 `cleanup_target_date` | DevOps / SRE |
| AI Oversight | Trust Zone (`Restricted`/`Standard`/`Low-risk`) | Restricted code has dual human deep review | Security Engineer |
| Sprint Capacity | Debt Register allocation | $\ge 15\text{--}20\%$ capacity for tech/comp debt | Product / Project Manager |

### 10. Pre-Release Sign-Off Checklist
- [ ] Confirm all child `implementation-result.json`, `code-review-finding.json`, and `test-report.json` map cleanly to slice IDs.
- [ ] Verify documentation deltas have been handed off to Technical Writer with exact changed vs preserved behavior.
- [ ] Confirm zero unverified Restricted-zone AI comprehension debt remains undocumented at sprint close.
- [ ] Confirm emergency kill-switch verification evidence exists before canary traffic reaches $1\%$ of production users.
- [ ] Verify OWASP ASI01–ASI10 and AST01–AST10 governance locks hold with zero lethal trifecta escalations.

Last updated: 2026-11-27
