# Probabilistic Delivery Forecasting, DAG Governance & Token FinOps Reference

Mathematical and operational specification for `manage-project-delivery` and the `project-manager` role.

## 0. Ownership & Threshold Policy

- PM authors human-facing delivery plans, status reports, risk logs, and forecast inputs. The executable `coordination-plan.json` graph is owned and published by Agent Coordinator; PM may draft inputs only.
- Numeric targets in this reference are **configurable default examples**. For each threshold, record the configured value, measurement method/source, named owner, measurement window, and fallback when telemetry is unavailable.
- `action-boundaries.yaml` and the PM role's Decision Boundaries are authoritative over any skill's `allowed-tools`; PM creates/writes planning artifacts but does not modify source code, deploy, or mutate shared infrastructure.

## 1. Kahn's DAG Cycle Check & Critical Path Method (CPM)

Before publishing or acting on a multi-agent phase graph $G = (V, E)$:
1. Validate task shape (`id` strings unique, numeric finite `optimistic`/`most_likely`/`pessimistic`, list-of-strings `depends_on`, valid relative `write_scope` globs), reject duplicates and unknown dependencies.
2. Compute in-degrees $d_{\text{in}}(v)$ and enqueue all nodes with $d_{\text{in}} = 0$.
3. Pop vertices iteratively, decrementing successor in-degrees in $O(|V| + |E|)$.
4. Assert $|\text{Order}| = |V|$; any unvisited node indicates a dependency cycle and fails planning closed.
5. Forward & backward CPM passes using expected PERT duration $\mu_i = \frac{O_i + 4M_i + P_i}{6}$:
   $$\text{ES}_v = \max_{u \to v} \text{EF}_u, \quad \text{EF}_v = \text{ES}_v + \mu_v, \quad \text{TotalFloat}_v = \text{LS}_v - \text{ES}_v$$
   Zero-float tasks form the Critical Path constraining launch.

`forecast_delivery.py` also rejects duplicate task IDs, malformed dependency types/unknown references, cycles, non-positive/non-integer iterations, and overlapping `write_scope` globs between tasks not ordered by the DAG. Scope globs must be relative (`**`, `*`, `?`, and character classes are supported); comparison is case-sensitive and does not model symlinks, `.gitignore` negation, or submodule boundaries, so normalize casing and record a manual isolation check wherever those factors could hide a collision.

## 2. Estimate-Driven Monte Carlo PERT Forecasting

The tool performs Monte Carlo simulation from **supplied three-point estimates** (`optimistic`, `most_likely`, `pessimistic`) and does not fabricate Git/CI telemetry. Where a connected telemetry pipeline exists, use it to calibrate the three-point inputs and record the source and model assumptions. Sample each task duration from a scaled Beta-PERT (shape $\lambda = 4$) across a configurable iteration count (default example $N=10,000$):
- **$P_{50}$ (Expected)**: 50% coin-flip odds — **never** promise externally.
- **$P_{85}$ (Committed Target, default)**: standard external stakeholder & release commitment tier.
- **$P_{95}$ (Conservative Envelope)**: regulated compliance / contract penalty ceiling.

Default buffer guidance: a 20% variance contingency buffer for critical milestones is a configurable default example, recorded with owner and measurement basis.

## 3. Token FinOps Budget Circuit Breakers & PromQL

Track workflow burn and Cost-Per-Task where billing telemetry exists:
$$\text{CPT} = \frac{\sum (\text{InputTokens} \cdot c_{\text{in}} + \text{CachedTokens} \cdot c_{\text{cache}} + \text{OutputTokens} \cdot c_{\text{out}} + C_{\text{eval}})}{N_{\text{verified tasks completed}}}$$

Default threshold examples (configurable; record source/owner):
- **60% Budget Consumed**: advisory notice to Project Manager.
- **75% Budget Consumed**: warning alert + downgrade non-critical subagents to lighter routing tier.
- **100% Budget Consumed**: halt automated dispatch until human re-scoping.
- **Prompt cache efficiency**: >60% default target measured via provider cache-read reporting; fall back to the provider billing split with the gap documented.
- **Telemetry fallback**: when billing/gateway/trace telemetry is unavailable, record the limitation and use manual spend checkpoints at the configured cadence.

## 4. Approval Gating & Permission Fatigue Defense

Gates follow `action-boundaries.yaml` tiers; the table below is a planning example, not an authorization override.

| Tier | Action Scope | Gate Mode | Default Dwell Target (configurable) |
| :--- | :--- | :--- | :--- |
| **Tier 1** | Read files, grep, lint, draft docs | Allowed / no human gate | N/A |
| **Tier 2** | Branch commits, sandbox tests | Async human-notify / policy route | N/A |
| **Tier 3** | PR merge, DB migration, external API write | Blocking human approve | Median $\le 4\text{h}$ default |
| **Tier 4** | Prod deploy, secrets rotation, PII/money transfer | Human approval + explicit in-session sign-off | Explicit release window |

Measure dwell from approval-request creation to first human action (ticket state-transition timestamps); name the owner and fall back to manual queue review when analytics telemetry is absent.

## 5. GIST Code Debt & EU AI Act Gates

Default ceilings (configurable; record measurement method/source, window, owner, and fallback):
- **14-Day Churn Ceiling**: $\frac{\text{Lines Deleted}}{\text{Lines Added} + \text{Lines Deleted}} \le 8\%$. Measurement: Git `log --numstat` over the trailing 14 days.
- **AST Duplication Ceiling**: $\le 15\%$. Measurement: clone/AST-token detector (e.g., `jscpd`) over the tracked source tree.
- **Commit Lineage Trailers**: `X-Agent-Model` + `X-Agent-Task-ID` where repository/CI policy supports provenance tagging; do not infer provenance beyond evidence.
- **EU AI Act Schedule**: Article 50 transparency & GPAI obligations live **2 Aug 2026**; C2PA legacy grace ends **2 Dec 2026**; Annex III high-risk enforcement **2 Dec 2027**; Annex I **2 Aug 2028**. PM tracks dates and escalates compliance decisions to the compliance/legal owner.
