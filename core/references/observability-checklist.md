# Observability Checklist

On-call readiness, structured logging, RED/USE metrics, distributed tracing.

## On-Call Readiness

- [ ] **Runbook exists** for every critical service (location: `docs/runbooks/`)
- [ ] **Escalation policy** documented with paging tiers
- [ ] **Dashboard** per service (Grafana/Datadog) with SLIs/SLOs
- [ ] **Alerting** on symptoms (not causes); <5% false positive rate
- [ ] **Postmortem template** with timeline, root cause, action items
- [ ] **Game days** quarterly for failure injection

## Structured Logging

```json
{
  "timestamp": "2026-12-06T10:30:00.123Z",
  "level": "info",
  "trace_id": "a1b2c3d4e5f6",
  "span_id": "f6e5d4c3b2a1",
  "service": "user-api",
  "version": "1.2.3",
  "message": "User authenticated",
  "user_id": "user_123",
  "duration_ms": 45
}
```

**Requirements:**
- [ ] JSON format, one line per event
- [ ] `trace_id`/`span_id` propagated via W3C `traceparent` header
- [ ] No PII/secrets in logs (use `user_id` not email)
- [ ] Levels: `debug`, `info`, `warn`, `error`, `fatal`
- [ ] Structured fields for queryability (no string interpolation in message)

## RED Metrics (Request-Error-Duration)

| Metric | Type | Description | Alert Threshold |
|--------|------|-------------|-----------------|
| `http_requests_total` | Counter | Total requests by route/method/status | N/A |
| `http_request_duration_seconds` | Histogram | Latency buckets (0.005, 0.01, 0.025, 0.05, 0.1, 0.25, 0.5, 1, 2.5, 5, 10) | p99 > 1s |
| `http_request_errors_total` | Counter | 5xx errors by route | rate > 0.1% |

## USE Metrics (Utilization-Saturation-Errors) — For Resources

| Resource | Metrics |
|----------|---------|
| CPU | `process_cpu_seconds_total`, `container_cpu_usage_seconds_total` |
| Memory | `process_resident_memory_bytes`, `container_memory_usage_bytes` |
| Disk | `node_filesystem_avail_bytes`, `container_fs_usage_bytes` |
| Network | `rate(container_network_receive_bytes_total[5m])` |
| GPU | `nvidia_gpu_utilization`, `nvidia_gpu_memory_used` |

## Distributed Tracing (OpenTelemetry)

- [ ] **Instrumentation**: Auto-instrumentation + manual spans for business logic
- [ ] **Sampling**: Tail-based (100% errors, 10% success) or probabilistic (1/100)
- [ ] **Context propagation**: W3C `traceparent`/`tracestate` headers
- [ ] **Exporter**: OTLP to Tempo/Jaeger/Datadog
- [ ] **Baggage**: User ID, feature flags, experiment variants

```go
// Go example
ctx, span := tracer.Start(ctx, "createUser",
    trace.WithAttributes(
        attribute.String("user.id", userID),
        attribute.String("feature.flag", "new-onboarding"),
    ),
)
defer span.End()
```

## Health Probes

```yaml
# Kubernetes probes
livenessProbe:
  httpGet:
    path: /health/live
    port: 8080
  initialDelaySeconds: 10
  periodSeconds: 10
readinessProbe:
  httpGet:
    path: /health/ready
    port: 8080
  initialDelaySeconds: 5
  periodSeconds: 5
```

**Requirements:**
- [ ] `/health/live` — process alive (no dependencies)
- [ ] `/health/ready` — can serve traffic (DB, cache, deps reachable)
- [ ] `/health/startup` — for slow-starting containers (AI models)

## SLIs / SLOs

| Service | SLI | SLO | Error Budget |
|---------|-----|-----|--------------|
| API Gateway | Availability | 99.9% | 43 min/month |
| API Gateway | Latency p99 < 500ms | 99% | 1% requests |
| Auth | Availability | 99.95% | 21 min/month |
| Database | Query p95 < 100ms | 99.9% | — |

## Alerting Rules (PrometheusRule)

```yaml
groups:
- name: sre-alerts
  rules:
  - alert: HighErrorRate
    expr: |
      sum(rate(http_requests_total{status=~"5.."}[5m])) by (service)
      /
      sum(rate(http_requests_total[5m])) by (service)
      > 0.01
    for: 2m
    labels:
      severity: critical
    annotations:
      summary: "High 5xx rate on {{ $labels.service }}"
      runbook_url: "https://runbooks.example.com/high-error-rate"
```

## Related
- `references/definition-of-done.md` — quality gates
- `core/policies/execution-sandbox.md` — sandbox tiers
- `core/observability/otel-genai.md` — GenAI-specific observability
- `core/observability/otel-collector-config.template.yaml` — collector config