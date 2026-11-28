# Probabilistic Delivery Forecasting, DAG Governance & Token FinOps Reference

Mathematical and operational specification for `manage-project-delivery` and the `project-manager` role.

## 1. Kahn's DAG Cycle Check & Critical Path Method (CPM)
Before dispatching any multi-agent phase graph $G = (V, E)$:
1. Compute in-degrees $d_{\text{in}}(v)$ and enqueue all nodes with $d_{\text{in}} = 0$.
2. Pop vertices iteratively, decrementing successor in-degrees in $O(|V| + |E|)$.
3. Assert $|\text{Order}| = |V|$; any unvisited node indicates a dependency cycle and fails planning closed.
4. Forward & backward CPM passes using expected PERT duration $\mu_i = \frac{O_i + 4M_i + P_i}{6}$:
   $$\text{ES}_v = \max_{u \to v} \text{EF}_u, \quad \text{EF}_v = \text{ES}_v + \mu_v, \quad \text{TotalFloat}_v = \text{LS}_v - \text{ES}_v$$
   Zero-float tasks form the Critical Path constraining launch.

## 2. Monte Carlo PERT Forecasting ($N = 10,000$)
Sample each task duration from a scaled Beta-PERT (or triangular/Beta approximation with shape $\lambda = 4$) across $N=10,000$ critical-path runs:
- **$P_{50}$ (Expected)**: 50% coin-flip odds — **never** promise externally.
- **$P_{85}$ (Committed Target)**: standard external stakeholder & release commitment tier.
- **$P_{95}$ (Conservative Envelope)**: regulated compliance / contract penalty ceiling.

## 3. Token FinOps Budget Circuit Breakers & PromQL
Track live workflow burn and Cost-Per-Task:
$$\text{CPT} = \frac{\sum (\text{InputTokens} \cdot c_{\text{in}} + \text{CachedTokens} \cdot c_{\text{cache}} + \text{OutputTokens} \cdot c_{\text{out}} + C_{\text{eval}})}{N_{\text{verified tasks completed}}}$$

- **60% Budget Consumed**: automated Slack/log advisory notice to Project Manager.
- **75% Budget Consumed**: warning alert + downgrade non-critical subagents to lighter routing tier.
- **100% Budget Consumed**: **Hard Circuit Breaker** halts automated dispatch until human re-scoping.

## 4. 4-Tier HITL Approval & Permission Fatigue Defense

| Tier | Action Scope | Gate Mode | Dwell SLA Target |
| :--- | :--- | :--- | :--- |
| **Tier 1** | Read files, grep, lint, draft docs | Autonomous (zero gate) | N/A |
| **Tier 2** | Branch commits, sandbox tests | Async human-notify | N/A |
| **Tier 3** | PR merge, DB migration, external API write | Blocking human approve | Median $\le 4\text{h}$ |
| **Tier 4** | Prod deploy, secrets rotation, PII/money transfer | Dual human sign-off | Explicit release window |

## 5. GIST Code Debt & EU AI Act Gates
- **14-Day Churn Ceiling**: $\frac{\text{Lines Deleted}}{\text{Lines Added} + \text{Lines Deleted}} \le 8\%$.
- **AST Duplication Ceiling**: $\le 15\%$.
- **Commit Lineage Trailers**: `X-Agent-Model` + `X-Agent-Task-ID`.
- **EU AI Act Schedule**: Article 50 transparency & GPAI obligations live **2 Aug 2026**; C2PA legacy grace ends **2 Dec 2026**; Annex III high-risk enforcement **2 Dec 2027**; Annex I **2 Aug 2028**.
