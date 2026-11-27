## Service Review: `checkout-api` (v2.14.0-rc1)

**Status:** Needs Work

### Blocking
1. `migrations/20261127_add_coupon_idx.sql:1` — `CREATE INDEX idx_coupons_code` lacks `CONCURRENTLY` and `SET lock_timeout = '2s';` (blocks writes on 14M-row table).

### Important
1. `deploy/helm/values-prod.yaml:42` — New `TAX_TIMEOUT_MS` env var added in code (`internal/config/tax.go:18`) is missing from production Helm values.

### Follow-Up
1. `SBOM`: Attach CycloneDX 1.6 artifact in release workflow step `build-sbom`.

### Validation
- build: pass (`go build ./...`)
- tests: pass (`go test -race ./...` — 148/148 passed)
- lint: pass (`golangci-lint run`)
- deploy checks: pass with caveats (`helm template` clean; staging chaos drill executed on 2026-11-26)

### Release Risks
- Pending concurrent index migration fix before production cutover; rollback image `v2.13.4` verified compatible with expanded schema.
