# Ecommerce Microservices Overlay

Production conventions for the 21-service Go/Kratos e-commerce microservices platform (rule-only overlay; workspace-specific operational skills live in `.agent/`).

Reserved for service-level, deployment-level, and architecture-level conventions for the ecommerce microservices family that do not belong in the portable core.

**Depends on:** `overlays/go-microservices`

## Current Production Stack (2026-11)

| Component | Version | Notes |
|-----------|---------|-------|
| Go | `1.27.4` | 21/21 Go services + `common` + CI `lint-test` on `1.27.4` |
| Framework | Kratos `v2.9.2` | HTTP/REST + gRPC dual servers |
| Shared Lib | `common v1.37.0` | Outbox, idempotency, Dapr events, gRPC client factory, middleware (Gin removed in `v1.37.0`) |
| DI | Wire (`google/wire`) | Compile-time `wire_gen.go` across service & worker binaries |
| DB | PostgreSQL + GORM + Goose | Transactional `InTx`, Goose migrations (`cmd/migrate/`) |
| Pub/Sub & State | Dapr + Redis + Elasticsearch | Event choreography, idempotent consumers, DLQ |
| Frontend | Next.js 16 + React 18 (`frontend`), React 18 + Vite (`admin`) | Via API Gateway |

## Future Target Stack (2026–2027 Migration)

Planned modernization targets (not yet adopted in the live 21-service codebase):

| Component | Version | Notes |
|-----------|---------|-------|
| Go | 1.25+ / 1.27+ | Container-aware GOMAXPROCS, `testing/synctest` |
| Kratos | **v3** | Breaking import path change from v2 |
| DI | Manual constructors / `goforj/wire` | `google/wire` archived |
| DB | `sqlc` + `pgx/v5` | Compile-time type-safe queries |
| Dapr | **1.15** | Jobs API GA, Workflow stable, binary state |
| Communication | **ConnectRPC** + gRPC-Go | ConnectRPC for new services |
| Observability | OTel Go 1.x | Compile-time instrumentation stable Jul 2026 |

## Scope & Files

- `rules/microservices-conventions.md`: Platform layout, `common v1.37.0` reuse rules, no-`replace` dependency policy, outbox/idempotency/DLQ, and port/GitOps sources of truth.
- Workspace operational assets (outside this portable pack): `.agent/skills/` (23 Go/Kratos/Dapr/GitOps skills), `.agent/workflows/` (7 workflows), `.agent/rules/microservices.md`, and `.agent/config/environment.sh`.
- Canonical maturity & service ports: `docs/SERVICE_INDEX.md` and `gitops/docs/PORT_ALLOCATION_STANDARD.md`.

## Usage

Load via `packs/ecommerce-team/manifest.yaml`:

```yaml
includes:
  - core
  - overlays/go-microservices
  - overlays/ecommerce-microservices
```

## Standard 2026 Alignment

This file is part of the agent-skills engineering pack. The 2026 upgrade
pass added this footer so every prose file in the pack carries a
consistent Standard 2026 pointer.

- **OWASP ASI**: applied as described in `core/roles/role-standard.md`
  (ASI01-ASI10) and the per-skill `## Security Guardrails (OWASP ASI)` sections.
- **Failure Modes**: the rule in this file can be violated by drift, missing
  context, or untracked exceptions. Concrete failure scenarios belong in the
  related skill or workflow's `### Failure Modes` section.
- **Output Contracts**: structured artifacts produced under this file must
  conform to schemas in `core/contracts/schemas/`.
- **Skill Toolbox Lock**: this file's rules are enforced by the role that
  owns the affected action; the runtime gate is
  `core/scripts/hooks/check-policy.py`.
- **Commit / publish gate**: changes that affect user-visible behavior
  follow the META-RULE in `core/rules/code.md` — no commit, no push, no
  publish without explicit user confirmation.

Last updated: 2026-11-23
