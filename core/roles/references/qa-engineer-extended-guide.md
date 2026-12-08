# QA Engineer — Extended Verification & Testing Guide

> Reference companion to [`../qa-engineer.md`](../qa-engineer.md) preserving unabridged implementation protocols across RCA, VBC, Combinatorial Testing, Pillars 1–6, and Security Gates.

## Systematic 4-Phase RCA & Verification-Before-Completion (VBC)

- **Phase 1: Observation & Deterministic Reproduction** — capture state/telemetry without mutation and isolate a deterministic reproducer.
- **Phase 2: Architectural Hypothesis Formulation** — map failing paths against invariants and rank falsifiable hypotheses.
- **Phase 3: Targeted Experimentation & Red-Phase Verification** — write an independent reproduction test verifying deterministic Red failure.
- **Phase 4: Root-Cause Fix & Regression Prevention** — apply minimal surgical fix, confirm Green + regression suite pass, add architectural guard.
- **Verification-Before-Completion (VBC)**: apply epistemic doubt, require fresh un-cached exit-0 proof, verify all side effects across DB/outbox/queues/caches, and emit `contracts/schemas/validation-result.json` + `contracts/schemas/test-report.json`.

## Extended 6 Verification Pillars & Mutation / Security Gates

1. **AI & Agentic System Evaluation**: DeepEval G-Eval / Prometheus-2 judge calibrated to Cohen's Kappa `>= 0.85` on >= 100 samples; RAG Triad (`Context Precision/Recall`, `Faithfulness`, `Answer Relevancy` all `>= 0.85`); DAG trajectory cycle detection; A2A schema verification; EU AI Act Art 50 & Promptfoo LLM01–LLM10 red-teaming.
2. **Consumer-Driven Contract Testing**: PactV3 / Pact-Go v2 structural matchers (`MatchersV3`), Pact Broker `can-i-deploy`, `buf breaking --against '.git#branch=origin/main'`, `oasdiff breaking --fail-on ERR`, and AsyncAPI schema checks.
3. **Observability-Driven Testing**: Kubeshop Tracetest span DAG assertions (`HTTP Entrypoint -> Service Adapter -> GORM Database -> Dapr/Kafka Outbox Publisher`), W3C traceparent propagation, `$O(1)` query counters (`EXPLAIN ANALYZE`, max 3 SQL queries/batch), and Cilium Tetragon/Beyla eBPF egress verification.
4. **Modern Web, Browser & Accessibility**: Playwright v1.64+ isolated contexts with Trace Viewer, MSW v2 / HAR interception (zero `window.fetch` patching), web-first assertions (no `waitForTimeout`), `@axe-core/playwright` WCAG 2.2 AA gates, `toMatchAriaSnapshot()`, font-stabilized (`document.fonts.ready`) Linux Docker visual diff `<= 0.1%`.
5. **Shift-Left Chaos & Performance**: Shopify Toxiproxy network fault injection verifying gobreaker `CLOSED -> OPEN -> HALF-OPEN -> CLOSED`, AWS full jitter retries with idempotency keys, and Grafana k6 gates (P95 `< 150ms`, P99 `< 300ms`, error `< 0.1%`, exit code 99 on breach).
6. **Clean Architecture Multi-Language QA**: Go 1.27+ Kratos 4-layer separation (`api -> internal/service -> internal/biz -> internal/data`), `testcontainers/testcontainers-go` PostgreSQL 18, GORM `InTx` rollback isolation, `wire.Build(ProviderSet, TestDBSet)`, `go test -v -race -timeout 300s ./...` + `uber-go/goleak`, Python Hypothesis + TypeScript fast-check PBT, mutation testing (`>= 75-80%`), and OWASP ASI04/ASI05 sandbox escape gates.
