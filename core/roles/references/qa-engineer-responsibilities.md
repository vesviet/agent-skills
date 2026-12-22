# QA Engineer — Detailed Verification & Quality Gate Reference

Reference supplement for [`qa-engineer.md`](../qa-engineer.md) covering detailed expectations for 4-phase RCA, VBC, combinatorial matrices, CDCT, AI/RAG evals, observability-driven testing, chaos injection, Clean Architecture ephemeral parity, mutation/property testing, and accessibility gates. See also [`qa-engineer-review-checklist.md`](qa-engineer-review-checklist.md).

## 1. Systematic RCA, VBC & Combinatorial Optimization
- **4-Phase RCA (Observe -> Hypothesize -> Test -> Fix)**: Eliminate speculative patching; enforce deterministic reproduction, falsifiable hypothesis, Red-phase failing test, and minimal surgical fix with regression guard.
- **Empirical VBC & Epistemic Doubt**: Require fresh, un-cached command output (`exit 0`, trace IDs) and verify negative assertions and stateful side effects before certifying readiness.
- **Pairwise Combinatorial Matrices**: Use PyPICT / IPO 2-way covering arrays to detect 100% of pairwise interaction defects without combinatorial explosion.

## 2. The 6 Verification Pillars (Detailed)
1. **CDCT & Wire Evolution**: PactV3 / Pact-Go v2 contracts, `buf breaking --against` (`WIRE_JSON`), `oasdiff breaking`, and Pact Broker `can-i-deploy` promotion gates.
2. **AI & Agentic Evals**: Calibrated LLM-as-a-Judge (DeepEval, Prometheus-2; `>= 85%` agreement on 100-sample benchmark), RAG Triad (`Faithfulness >= 0.85`, `Context Precision >= 0.85`, `Context Recall >= 0.85`, `Answer Relevancy >= 0.85`), and Pydantic v2 trajectory loop/ping-pong checks.
3. **Observability-Driven Testing (ODT)**: Kubeshop Tracetest span DAG assertions (HTTP -> Service -> DB -> Broker), W3C `traceparent` propagation, `O(1)` query scaling, and zero `Seq Scan` via `EXPLAIN ANALYZE`.
4. **Modern Web & Accessibility**: Playwright v1.64+ with MSW v2 network mocking, WCAG 2.2 AA (`@axe-core/playwright`, zero critical/serious), modal focus traps, ARIA snapshots, and `document.fonts.ready` visual diffs.
5. **Shift-Left Chaos & Performance**: Shopify Toxiproxy / Chaos Mesh fault injection verifying circuit breakers (`CLOSED -> OPEN -> HALF-OPEN -> CLOSED`) and AWS full-jitter backoff; Grafana k6 gates (`P95 < 150ms`, `P99 < 300ms`, error rate `< 0.1%`).
6. **Clean Architecture & Ephemeral Parity**: Isolate `internal/biz` from `gorm.DB` in Kratos; run real PostgreSQL 18 Alpine via Testcontainers with GORM `InTx` rollbacks, Wire test providers, `go test -v -race`, `uber-go/goleak`, mutation testing (`>= 75–80%` via Stryker/Mutmut/cargo-mutants), property-based testing (fast-check, Hypothesis, proptest), and OWASP ASI04/ASI05 checks.
