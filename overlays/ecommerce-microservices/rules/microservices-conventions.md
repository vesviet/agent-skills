# Ecommerce Microservices Conventions

Project-family standards for the 21 Go/Kratos microservices and 2 frontends in this workspace. All roles working in the `ecommerce-microservices` overlay MUST follow these conventions alongside `overlays/go-microservices/rules/go-conventions.md`.

## Service Topology And Layout

- **Platform Footprint**: 21 Go microservices (`16` Production-ready, `5` Near-prod) + 2 frontend apps (`frontend` Next.js 16, `admin` React 18 + Vite).
- **Clean Architecture Layers**: Service-oriented Go repos separate `api/<service>/v1/` (Proto contracts), `internal/service/` (gRPC/HTTP adapters), `internal/biz/` (domain entities & usecases — never import `gorm.DB` directly), and `internal/data/` (persistence & external clients). Platform services like `gateway` follow their own layout (`handler/`, `router/`, `proxy/`) — verify before assuming standard directories.
- **Tri-Binary Pattern**: DB-backed services split `cmd/<service>/` (or `cmd/server/`) for API traffic, `cmd/worker/` for outbox/cron/PubSub workers, and `cmd/migrate/` for Goose SQL migrations.
- **Wire DI Regeneration**: Whenever constructors or providers change, regenerate Wire for **both** main and worker binaries (`wire` / `wire gen ./...`) and never hand-edit `wire_gen.go`.

## Shared Library And Dependency Rules

- **Current Baseline**: Go `1.27.4`, Kratos `v2.9.2`, `gitlab.com/ta-microservices/common v1.37.0`, OpenTelemetry, and `go-redis/v9` across all `21/21` Go services. Legacy Gin middleware has been removed in `common v1.37.0`; use Kratos HTTP/gRPC middleware from `common/middleware`.
- **Reuse First**: Before adding new helpers in any service or `common`, search existing `common/` packages (`data/`, `utils/`, `repository/`, `client/`, `events/`, `outbox/`, `worker/`, `registry/`, `config/`, `idempotency/`, `errors/`, `middleware/`, `observability/`, `security/`, `validation/`).
- **No `replace` Directives**: Never add Go module `replace` directives for service-to-service or `common` development. Always pull tagged versions (`go get gitlab.com/ta-microservices/common@v1.37.0` or target release) and run `go mod tidy`.

## Reliability, Data, And Events

- **Transactions & Outbox**: Wrap multi-write mutations in `InTx` and publish domain events via the transactional outbox (`common/outbox`) rather than fire-and-forget PubSub writes.
- **Idempotency & DLQ**: Event consumers must deduplicate via `common/idempotency` and route poison messages to DLQ handlers.
- **Migrations**: Use Goose format in `migrations/` (`cmd/migrate/`) and annotate non-transactional DDL (e.g., `CREATE INDEX CONCURRENTLY`) with `-- +goose NO TRANSACTION`.

## Deployment, Ports, And Sources Of Truth

- **Canonical Docs**: `docs/SERVICE_INDEX.md` (maturity, versions, ports), `docs/CODEBASE_INDEX.md` (30-repo map), and `gitops/docs/PORT_ALLOCATION_STANDARD.md` (HTTP/gRPC port allocation).
- **GitOps & CI**: Image builds and GitOps tag updates run via `gitlab-ci-templates` (`golang:1.27.4-alpine` for `lint-test`). Never build images locally with Docker or manually bump `newTag` in `gitops/apps/*/overlays/*/kustomization.yaml`.
- **Workspace Skills**: Repo-specific execution skills (`23` Go/Kratos/Dapr/GitOps skills) and `7` workflows live in the workspace `.agent/` directory (indexed in `docs/MICROSERVICES_AGENT_SKILLS_INDEX.md`).

Last updated: 2026-11-23
