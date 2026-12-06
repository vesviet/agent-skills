# Performance Checklist

Core Web Vitals targets, frontend/backend budgets, and measurement commands.

## Core Web Vitals (Google 2024 Thresholds)

| Metric | Good | Needs Improvement | Poor | Target |
|--------|------|-------------------|------|--------|
| **LCP** (Largest Contentful Paint) | ≤2.5s | 2.5–4.0s | >4.0s | **<2.5s** |
| **INP** (Interaction to Next Paint) | ≤200ms | 200–500ms | >500ms | **<200ms** |
| **CLS** (Cumulative Layout Shift) | ≤0.1 | 0.1–0.25 | >0.25 | **<0.1** |
| **FCP** (First Contentful Paint) | ≤1.8s | 1.8–3.0s | >3.0s | <1.8s |
| **TTFB** (Time to First Byte) | ≤800ms | 800–1800ms | >1800ms | <800ms |

## Frontend Budgets (Per Slice)

| Resource | Budget | Enforcement |
|----------|--------|-------------|
| Total JS (gzipped) | ≤170 KB | Webpack/Vite bundle analyzer |
| Total CSS (gzipped) | ≤50 KB | Bundle analyzer |
| Fonts | ≤2 weights × 2 formats | `font-display: swap` |
| Images | WebP/AVIF; responsive `srcset` | Lighthouse CI |
| Third-party scripts | ≤50 KB main thread | `partytown` or lazy load |

## Backend Targets

| Metric | Target | Measurement |
|--------|--------|-------------|
| p50 latency | <100ms | Prometheus `histogram_quantile(0.5, ...)` |
| p95 latency | <300ms | Prometheus |
| p99 latency | <500ms | Prometheus |
| Error rate | <0.1% | `rate(http_requests_total{status=~"5.."}[5m])` |
| Throughput | >1000 req/s | Load test (k6/vegeta) |
| Cold start (serverless) | <500ms | AWS Lambda / Cloudflare Workers |

## Database

- [ ] Connection pool: `max_connections` ≥ 2× CPU cores; `pool_mode=transaction` (PgBouncer)
- [ ] Query latency p95 < 50ms (indexed lookups)
- [ ] No N+1 queries (DataLoader / batch loading)
- [ ] Read replicas for read-heavy workloads
- [ ] Partitioning for tables > 100GB

## Caching

- [ ] Cache-Control: `public, max-age=31536000, immutable` for hashed assets
- [ ] Cache-Control: `private, max-age=0, must-revalidate` for HTML
- [ ] CDN: edge cache hit rate > 95%
- [ ] Redis: TTL jitter (±10%) to prevent thundering herd
- [ ] Stale-while-revalidate for non-critical data

## Measurement Commands

```bash
# Lighthouse CI (local)
npx lhci autorun --collect.numberOfRuns=3

# k6 load test
k6 run --vus 100 --duration 30s tests/load/api.js

# Web Vitals (real user monitoring)
# Add @vercel/speed-insights or web-vitals library to app

# Bundle analysis
npx vite-bundle-analyzer dist/stats.html
# or
npx webpack-bundle-analyzer dist/stats.json

# Go pprof
go tool pprof http://localhost:6060/debug/pprof/profile?seconds=30

# Python profiling
python -m cProfile -o profile.stats app.py
snakeviz profile.stats
```

## CI Gates

```yaml
# .github/workflows/performance.yml
- name: Lighthouse CI
  run: npx lhci autorun
  env:
    LHCI_GITHUB_APP_TOKEN: ${{ secrets.LHCI_TOKEN }}

- name: Bundle size check
  run: |
    npx bundlesize
    # budgets: { "dist/*.js": "170KB", "dist/*.css": "50KB" }

- name: Load test (k6)
  run: k6 run --vus 50 --duration 60s tests/load/smoke.js
```

## Related
- `references/definition-of-done.md` — quality gates
- `references/accessibility-checklist.md` — a11y impacts performance
- `core/policies/execution-sandbox.md` — sandbox tiers affect cold start
- `core/scripts/run-pressure-evals.py` — behavioral perf under pressure