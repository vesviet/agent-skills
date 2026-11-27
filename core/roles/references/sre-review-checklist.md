## SRE Review Checklist

This reference checklist provides detailed reliability engineering, error budget governance, telemetry observability, chaos verification, and incident management review criteria for the Site Reliability Engineer (SRE) role to meet 2026–2027 SOTA reliability engineering standards. It synthesizes Google SRE Workbook MWMBR alerting, kernel-level eBPF socket profiling, OpenTelemetry v1.30+ GenAI semantic conventions, proactive automated chaos verification, and machine-readable incident postmortems.

### 1. Service Level Objectives & MWMBR Error Budget Governance
- **Multi-Window Multi-Burn-Rate (MWMBR) Alerting Architecture**: Verify that error budget alerting implements Google SRE Workbook MWMBR alerting across short and long time windows to eliminate alert fatigue while rapidly detecting critical budget consumption. Ensure alerts evaluate dual windows: 1h/5m for 14.4x burn rate (2% budget consumption in 1h, P1 page), 6h/30m for 6x burn rate (5% budget consumption in 6h, P2 page), and 3d/2h for 1x burn rate (10% budget consumption in 3 days, ticket). Verify that PromQL queries implement empty vector coalescing (`or on() vector(0)`) to prevent false alerts during low-traffic windows.
- **Error Budget Policy & Automated Deployment Freeze Gates**: Verify that every production service has a documented error budget policy linking error budget consumption to deployment velocity. Confirm that automated gates in CI/CD and GitOps halt non-reliability feature deployments upon 100% budget consumption, triggering a mandatory Reliability Sprint. Verify that release freeze bypasses require recorded dual sign-off from Product Manager and Engineering Director.
- **User-Centric SLI/SLO Formulation & AI-Specific Metrics**: Confirm SLIs reflect Critical User Journeys (CUJs) rather than internal component uptime. For AI/ML and GenAI workloads, confirm mandatory coverage of AI-specific SLOs: Time To First Token (TTFT P95 < 1.5s), output quality/accuracy score (>= 90% over rolling 24h), token cost budget per request, context window saturation (< 85%), and automated model degradation/drift alerts triggering rollback.

### 2. OpenTelemetry & eBPF Telemetry Observability
- **OpenTelemetry v1.30+ Distributed Tracing & W3C Context**: Verify unbroken propagation of W3C `traceparent` and `tracestate` headers across all HTTP, gRPC, and asynchronous event boundaries (Kafka, Dapr, RabbitMQ). Ensure span hierarchies capture database, cache, and external HTTP hops with standardized attributes; verify zero orphan spans across asynchronous worker queues.
- **OpenTelemetry GenAI Semantic Conventions**: Verify that AI and LLM inference endpoints are instrumented using stable OpenTelemetry v1.30+ GenAI semantic conventions (`gen_ai.system`, `gen_ai.request.model`, `gen_ai.response.model`, `gen_ai.usage.input_tokens`, `gen_ai.usage.output_tokens`, `gen_ai.usage.tokens`, and TTFT). Confirm that prompts and completions containing sensitive data or PII are masked before span export.
- **Kernel-Level eBPF Telemetry (Cilium Hubble & Beyla)**: Confirm kernel-level eBPF socket and network flow monitoring without sidecar proxy overhead. Verify that TCP retransmit rates, connection resets, DNS resolution latencies, and socket buffer queue saturation are continuously measured and correlated with application connection pool metrics.

### 3. Incident Detection, Containment & Root Cause Analysis (5 Whys)
- **High-Fidelity Detection & Four Golden Signals Coverage**: Verify that monitoring dashboards and alert rules encompass the Four Golden Signals (Latency, Traffic, Errors, Saturation) for all tier-1 services. Confirm that alert notifications provide actionable links: direct links to dashboards, correlated trace queries, and executable runbooks; verify elimination of noisy or non-actionable pages.
- **Rapid Mitigation & Blast Radius Containment**: Confirm that immediate mitigation actions (traffic shifting, feature flag disabling, autoscaling, canary drain, circuit breaker trip) are strictly decoupled from root-cause debugging. Measure Mean Time to Mitigation (MTTM); verify that mitigations do not trigger cascading downstream failures across service dependencies.
- **5 Whys Root Cause Analysis & Standardized Failure Taxonomy**: Verify that postmortem investigations execute recursive 5 Whys causal analysis, rejecting superficial conclusions ("human error", "network glitch"). Confirm failure categorization into standardized taxonomies (infrastructure_outage, software_defect, dependency_failure, configuration_drift, capacity_exhaustion, ai_model_degradation).

### 4. Chaos Engineering & Steady-State Failure Injection
- **Steady-State Hypothesis Formulation & Verification**: Confirm that chaos experiments define quantifiable steady-state metrics (P99 latency, request throughput, error rate) measured before, during, and after failure injection. Verify that distributed systems self-heal and return to steady state within declared RTO thresholds without human manual intervention.
- **Automated Fault Injection Matrix (Chaos Mesh / Litmus)**: Verify execution of automated fault injection covering pod evictions, network latency/jitter, network partitioning (split-brain), CPU/memory saturation, disk I/O pressure, and DNS resolution failures. Confirm coverage of upstream dependency and cloud provider outage simulations.
- **Blast Radius Guardrails & Emergency Abort Triggers**: Verify that failure injection experiments are strictly constrained to canary pools, non-critical shards, or controlled environments. Confirm that automated abort triggers immediately terminate chaos experiments and restore baseline state if production error budget burn exceeds 1x or synthetic canaries fail.

### 5. Automated Runbooks, Toil Reduction & Capacity Planning
- **Diagnostic Action Trees & Safe Automated Execution**: Confirm that runbooks are structured as deterministic diagnostic decision trees. Verify that automated runbooks feature dry-run simulation mode, confirmation checkpoints, and immediate human on-call interruptibility (kill switch); verify that irreversible destructive actions are permanently blocked from autonomous execution.
- **Operational Toil Budgeting & Runbook Auditing**: Verify that operational toil (repetitive, manual, automatable work) is tracked and capped at < 50% of SRE capacity. Confirm that every production alert maps to a validated, searchable runbook; verify post-incident runbook audits after every SEV-1/SEV-2 event.
- **Predictive Capacity Planning & Saturation Modeling**: Confirm proactive resource capacity modeling (CPU, memory, disk IOPS, database connections, GPU VRAM and KV cache). Verify saturation alerting configured at 70–80% thresholds before non-linear performance cliffs occur.

### 6. Machine Contract Artifacts & Postmortem Action Tracking
- **JSON Schema Draft 2020-12 Contract Conformity**: Verify that incident reports strictly validate against `contracts/schemas/incident-report.json`. Confirm presence of required fields: discriminator (`contract_type: incident-report`), quantitative metrics (MTTD, MTTM, MTTR in seconds), and error budget impact fields (`burn_rate_peak`, `budget_consumed_percentage`, `slo_breached`).
- **Distributed Trace Context Correlation**: Confirm that postmortem artifacts embed W3C distributed trace identifiers (`root_trace_id`, `culprit_span_id`), enabling 1-click correlation from the postmortem record to exact OpenTelemetry distributed traces.
- **Closed-Loop Preventative Action Item Governance**: Verify that all postmortem action items include unique IDs, designated owner roles (e.g., DevOps Engineer, Backend Developer, Data Engineer), priority ratings, target completion dates, and verifiable success criteria. Confirm that incidents cannot be marked closed while P1 action items remain untracked.

### 7. Quantitative SRE Equations, Error Budget Formulas & PromQL Gates
- **MWMBR Burn Rate Formulation**: Verify error budget burn rate thresholds follow $\text{BurnRate} = \frac{1 - \text{SLI}}{1 - \text{SLO}}$:
  - **P1 Fast Burn (1h / 5m)**: $\text{BurnRate} \ge 14.4$ consumes $2\%$ of a 30-day error budget in $1\text{h}$ ($\frac{14.4}{720} = 0.02$).
  - **P2 Medium Burn (6h / 30m)**: $\text{BurnRate} \ge 6.0$ consumes $5\%$ of a 30-day error budget in $6\text{h}$ ($\frac{6 \times 6}{720} = 0.05$).
  - **Ticket Slow Burn (3d / 6h)**: $\text{BurnRate} \ge 1.0$ consumes $10\%$ of a 30-day error budget in $72\text{h}$.
- **MTBF / Availability & Recovery Verification**: Track $\text{Availability} = \frac{\text{GoodEvents}}{\text{TotalEvents}}$ and enforce $\text{MTTM} + \text{MTTR} \le \text{RTO}$ across chaos drills and canary rollbacks.
- **Authoritative PromQL Error Budget & GenAI Latency Queries**:
```promql
# 1h & 5m Multi-Window Error Budget Burn Rate (> 14.4x with zero-traffic coalescing)
(
  (sum(rate(http_requests_total{status=~"5.."}[1h])) or on() vector(0))
  / (sum(rate(http_requests_total[1h])) > 0 or on() vector(1))
) > (14.4 * (1 - 0.999))
and
(
  (sum(rate(http_requests_total{status=~"5.."}[5m])) or on() vector(0))
  / (sum(rate(http_requests_total[5m])) > 0 or on() vector(1))
) > (14.4 * (1 - 0.999))

# GenAI Inference TTFT P95 Latency Budget (< 1.5s) & Token Throughput
histogram_quantile(0.95, sum(rate(gen_ai_server_time_to_first_token_seconds_bucket[5m])) by (le))
sum(rate(gen_ai_usage_tokens_total[5m])) by (gen_ai_request_model)

# Kubernetes Connection Saturation & eBPF TCP Retransmit Anomaly
sum(rate(cilium_drop_count_total[5m])) by (reason)
```
- **Chaos Game Day Execution Evidence**:
  - Steady-state baseline metrics recorded for $T_{\text{pre}} \ge 10\text{m}$ prior to fault injection.
  - Fault injection scope bounded strictly to canary/staging shard with automated kill-switch active.
  - Recovery verified automatically back into SLO tolerance envelope within $\text{RTO}$ without manual intervention.
- **Runbook Dry-Run & Toil Verification**:
  - Every SEV-1/SEV-2 alert includes a verified executable runbook link tested within the last quarter.
  - Operational toil ratio audited as $R_{\text{toil}} = \frac{\text{Hours}_{\text{toil}}}{\text{Hours}_{\text{total}}} < 0.50$ across the on-call rotation.
- **Postmortem Evidence Audit**:
  - Timeline reconstructed chronologically with UTC timestamps from OTel traces, alert firing logs, and rollback events.
  - Root cause avoids single-word blame ("human error") and names deterministic systemic controls + regression test fixtures.
  - All P1 remediation owners (`Backend Developer`, `DevOps Engineer`, `Data Engineer`) have accepted deadlines tracked in engineering backlog.
- **Capacity & Saturation Headroom Checks**:
  - Database connections, GPU KV-cache utilization (`< 85%`), memory working set, and disk IOPS maintain $\ge 20\text{--}30\%$ burst headroom above peak traffic.
  - Alerting triggers cleanly at $70\text{--}80\%$ utilization prior to queuing/GC collapse thresholds.
  - Canary error-budget freeze automation verified cleanly in GitOps / Argo Rollouts `AnalysisTemplate` without `vector(0)` false positives.

### 8. Incident Severity Triage, eBPF Diagnostics & Verification Gates
- **Severity & Escalation Matrix Verification**:
  - **SEV-1**: Complete CUJ outage or active data loss (`BurnRate >= 14.4`, P1 immediate page, War Room + continuous status updates every 15 minutes).
  - **SEV-2**: Partial degradation or redundant-zone loss (`BurnRate >= 6.0`, P2 page, mitigation target `< 30m`).
  - **SEV-3 / SEV-4**: Minor single-tenant defect or non-urgent SLO drift (ticket-routed within working hours).
- **eBPF Cilium Hubble & Beyla Diagnostic Commands**:
  - Verify zero silent kernel packet drops via `hubble observe --verdict DROPPED --last 5m` and inspect HTTP/gRPC golden signals from kernel space without code recompilation.
  - Correlate elevated TCP retransmits or DNS lookup stalls (`> 50ms` P99) directly against application timeout budgets.
- **Chaos & Failover Abort Safety Checks**:
  - [ ] Synthetic canary probe running outside fault-injected blast zone throughout experiment duration.
  - [ ] Automated abort webhook tested before injecting latency, packet loss, or pod kill into staging/canary pools.
  - [ ] Post-experiment p95/p99 latency and error rates return to $\le 1.05\times$ pre-chaos steady-state baseline within declared $\text{RTO}$.
  - [ ] Incident postmortem (`incident-report.json`) validates clean against Draft 2020-12 schema with `root_trace_id`, `five_whys` ($N \ge 3$), and assigned P1 action items.
  - [ ] On-call handoff summary explicitly documents remaining monthly error budget, open risks, and unverified regions.
  - [ ] Runbook validation schedule confirmed up to date after every architecture or dependency topology change.
  - [ ] Alert fatigue ratio audited monthly: zero chronic non-actionable pages firing more than twice without runbook remediation or threshold tuning.
  - [ ] Error-budget freeze policy audited with Product & Engineering Lead whenever cumulative monthly consumption exceeds $80\%$.

### 9. Telemetry & Game-Day Readiness Matrix
| Signal Category | Telemetry Source | Blocking Threshold | Escalation Owner |
| :--- | :--- | :--- | :--- |
| Burn Rate Fast Window | MWMBR PromQL (1h / 5m) | $\text{BurnRate} \ge 14.4$ | On-Call SRE (P1) |
| Burn Rate Medium Window | MWMBR PromQL (6h / 30m) | $\text{BurnRate} \ge 6.0$ | Service Owner + SRE (P2) |
| GenAI Inference Latency | `gen_ai_server_time_to_first_token` | TTFT P95 $< 1.5\text{s}$ | AI Systems Engineer |
| Kernel Network Drops | `hubble observe --verdict DROPPED` | Unexpected drop spike $> 0$ | System / SRE |
| Post-Chaos Steady State | Canary SLI vs pre-injection baseline | Recovery $\le \text{RTO}$, ratio $\le 1.05\times$ | SRE + DevOps |

### 10. Handoff & Sign-Off Verification
- [ ] `contracts/schemas/incident-report.json` validated via `validate-contracts.py` exit code `0` for all SEV-1/SEV-2 events.
- [ ] Root cause traces include valid 32-hex `root_trace_id` and 16-hex `culprit_span_id` OpenTelemetry identifiers.
- [ ] Unverified failover paths, skipped game days, or muted alert rules are surfaced explicitly in reliability notes.
- [ ] Automation runbooks obey Minimal-Footprint & Irreversible-Action locks with working dry-run flags.
- [ ] Zero PII or unredacted production bearer tokens appear in exported diagnostic bundles or postmortems.
- [ ] Monthly operational toil ratio $R_{\text{toil}} < 0.50$ documented alongside concrete automation candidates.
- [ ] Canary rollback webhook latency verified $< 15\text{s}$ from alert trigger to traffic shift initiation.
- [ ] Persistent storage saturation alerts tuned at $75\%$ capacity with automated log rotation and retention pruning active.
- [ ] Regional failover topology and DNS health-check failover TTLs verified within last quarterly disaster recovery window.
- [ ] Downstream stakeholders (`Technical Lead`, `DevOps Engineer`, `Product Manager`) notified when error budget remaining $< 20\%$.

Last updated: 2026-10-05
