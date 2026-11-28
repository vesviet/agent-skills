# DoR, DoD, SPIDR Slicing & AI Probabilistic Acceptance Reference

Operational reference for `manage-product-backlog` and the `product-owner` role.

## 1. The DEEP Backlog Rubric
- **D — Detailed Appropriately**: Top 1–2 sprints carry complete DoR `feature-ticket.json` specs; items 2+ quarters out stay epic-level hypotheses.
- **E — Estimated**: Active sprint candidates carry empirical effort sizes validated by Technical Lead / Engineers.
- **E — Emergent**: Backlog order mutates based on Sprint Review telemetry, production error overrides, and assumption test outcomes.
- **P — Prioritized**: Ordered by economic Cost of Delay ($\text{WSJF} = \frac{\text{Cost of Delay}}{\text{Job Size}}$), balancing feature bets with protected resilience work.

## 2. SPIDR Vertical Slicing Playbook
When a story exceeds ~2–3 engineering days or blurs multiple concerns, slice strictly vertically:

| Axis | Split Strategy | Example Vertical Slice |
| :--- | :--- | :--- |
| **S — Spike** | Isolate technical/model unknown into time-boxed probe | *"Spike: Benchmark prompt tool-call latency on 50 real invoices"* |
| **P — Paths** | Split happy path from edge/manual exception path | Slice 1: Happy-path card payment; Slice 2: Retry + manual review fallback |
| **I — Interfaces** | Launch simpler interface first | Slice 1: API/JSON + minimal admin UI; Slice 2: Rich dashboard polish |
| **D — Data** | Narrow supported entities/formats initially | Slice 1: VND domestic invoices only; Slice 2: Multi-currency FX invoices |
| **R — Rules** | Apply core rule first, layer complex tiering next | Slice 1: Flat tax validation; Slice 2: Progressive volume-tier exemptions |

## 3. 10-Point Definition of Ready (DoR)
A ticket enters Sprint Planning ONLY when all 10 pass:
1. Clear `As a <role>, I want <capability>, so that <outcome>` value statement.
2. Linked to an active Product Goal / Sprint Goal metric.
3. Explicit **Preserved Behavior** and **Changed Behavior** statements.
4. Atomic BDD `Given / When / Then` scenarios (`When` has exactly 1 action verb).
5. Explicit negative & exception failure guarantees defined.
6. End-to-end vertical slice (crosses UI/API/data boundaries cleanly).
7. External contracts, fixtures, and upstream dependencies unblocked.
8. Effort $\le 3$ engineering days.
9. Data classification & privacy impact assessed (`data-classification.yaml`).
10. If AI-backed: probabilistic thresholds, Golden Eval ref, HITL trigger, and graceful degradation fallback specified.

## 4. 10-Point Definition of Done (DoD)
An increment is accepted at Sprint Review ONLY when all 10 pass:
1. Unit, integration, and contract tests pass 100% (exit code 0).
2. Core/AI logic achieves mutation testing floor ($\ge 75\%$ mutants killed).
3. Static analysis, linting, and production build pass cleanly.
4. Security / OWASP ASI & AST10 policy checks pass.
5. Preserved behavior regression checks verified clean.
6. Structured observability telemetry active (latency p95/p99, error counters).
7. AI CI Evals Triad passes Golden Dataset ($\ge 100$ cases, hallucination $< 1.0\%$, zero $> 2.0\%$ drop).
8. EU AI Act Article 50 user disclosure and C2PA provenance verified when applicable.
9. Release notes / operator documentation deltas updated.
10. Verified in staging / preview environment.

## 5. AI Probabilistic Sign-Off & Graceful Degradation
$$\text{F1} = \frac{2 \cdot P \cdot R}{P + R} \ge 0.87, \quad \text{Hallucination Rate} < 1.0\%, \quad \text{OverrideRate} = \frac{N_{\text{human overrides}}}{N_{\text{AI suggestions}}}$$
- **Timeout / Upstream 5xx**: Degrade to deterministic fallback or clean retry prompt without corrupting state.
- **Confidence $< \theta$**: Halt autonomous write; route to HITL queue with full context payload and audit timestamp.
- **70/30 Capacity Protection**: Maintain `roadmap_pct <= 70` so bugs, refactoring, and **Prompt/Context Debt** (eval fixture maintenance, RAG chunk refresh, `AGENTS.md` sync) never starve.
