# Resilient Service Client & Circuit Breaker Specifications

Normative reference for `add-service-client`: Connect/gRPC/HTTP narrow interfaces, AWS full-jitter exponential backoff, single-canary probe circuit breakers, and zero-trust workload identity.

## 1. Timeout & Resilience Equations

- **Connect Timeout**: $\le 2,000\text{ ms}$; **Request Timeout**: explicit per-RPC SLA (never library infinite defaults).
- **AWS Full Jitter Backoff**:
  $$T_{\text{sleep}} = \text{random}\!\left(0, \min(T_{\max}, T_{\text{base}} \times 2^{\text{attempt}})\right)$$
- **Circuit Breaker FSM (`CLOSED` -> `OPEN` -> `HALF-OPEN`)**:
  - Trip `CLOSED -> OPEN` when sliding window error ratio $\ge 50\%$ with $N_{\min} \ge 20$ samples.
  - Cool down for $T_{\text{open}} \ge 15\text{s}$ before transitioning `OPEN -> HALF-OPEN`.
  - **Single-Canary Probe Lock**: Hold an atomic CAS flag / Redis probe lock so strictly **1** request executes in `HALF-OPEN` while concurrent traffic fails fast until recovery confirms.

## 2. Error Normalization Boundary

Remote transport errors (`HTTP 4xx/5xx`, `gRPC codes.Unavailable`) MUST map into closed domain errors inside the adapter layer:
- `400/422` -> `DomainValidationError` (non-retryable)
- `401/403` -> `DownstreamAuthError` (non-retryable; trigger credential refresh check)
- `408/429/502/503/504` -> `TransientDependencyError` (retryable only with `Idempotency-Key` for writes)

## 3. Authentication & Zero-Trust Telemetry

- Internal service-to-service: **SPIFFE/SPIRE mTLS** (`SVID` auto-rotation); Cross-cloud: **OIDC Workload Identity**; User context: short-lived scoped **JWT**.
- Propagate W3C `traceparent`; emit OTel spans with `peer.service`, `rpc.method`, `http.response.status_code`; scrub PII and `Authorization` headers per `core/policies/data-classification.yaml`.
