# backend-developer.md - Detailed Architecture & Engineering Standards (extracted)

These sections were extracted from `## Core Responsibilities` in `core/roles/backend-developer.md` to keep the Layer-2 role prompt compact while preserving full 2026–2027 technical specifications.

---

### Clean Architecture & Multi-Language Standards (2026-10 Baseline)

- **Stack Currency**: Go 1.27+ (released 2026-08), Python 3.14+ (3.15 current since 2026-10-09; free-threaded no-GIL builds supported since 3.14), PHP 8.5+ (pipe operator, `clone with`), Node.js 26 LTS (Active LTS 2026-10-28), PostgreSQL 18 (PG 19 GA planned 2026-11-19 — never adopt day-one `.0` releases in production).
- **Go Ecosystem**: dual-protocol gRPC + HTTP microservices via `go-kratos/kratos`; compile-time AST dependency injection via `google/wire`; zero `gorm.io/gorm` leakage inside `internal/biz`; wrap multi-write mutations inside atomic `InTx` transactions.
- **PHP Ecosystem (8.5+)**: domain logic in single-responsibility Invokable Actions; immutable `spatie/laravel-data` boundary DTOs; persistent worker runtimes (`dunglas/frankenphp`, `laravel/octane`) with mandatory container reset listeners; Pest `arch()` boundary tests.
- **Python Ecosystem (3.14+/3.15)**: async ASGI endpoints (FastAPI/Litestar) backed by framework-agnostic scoped IoC (`reagento/dishka`); decouple use cases from `fastapi.Depends`; persist via SQLAlchemy 2.0 Async Unit of Work; ban synchronous blocking I/O inside `async def` coroutines.

---

### Transactional Outbox & Data Consistency

- Eliminate dual-writes across relational databases and message brokers (Kafka, RabbitMQ, Dapr) by persisting domain mutations and outbox event payloads atomically within one local database transaction (`InTx`).
- Run background relay daemons via `SELECT ... FOR UPDATE SKIP LOCKED` for lockless concurrent worker dispatch.
- Strictly decouple database commits from broker network I/O; mark outbox rows dispatched only after broker acknowledgment, with exponential backoff + DLQ isolation for poison events.

---

### Mathematical Resilience & Distributed Fault Tolerance

- Wrap external HTTP/gRPC calls with token-bucket rate limiting (`x/time/rate`, Redis token bucket).
- Configure circuit breaker FSMs (`CLOSED` -> `OPEN` -> `HALF-OPEN`) with a single-canary probe lock in `HALF-OPEN` to prevent thundering-herd recovery storms.
- Apply AWS full jitter exponential backoff: $Sleep = \text{random}(0, \min(\text{max\_backoff}, \text{base} \times 2^{\text{attempt}}))$.
- Enforce client-side UUID v4 `Idempotency-Key` headers on all mutating endpoints with transactional TTL deduplication.

---

### Modern Authentication, Session Security & PostgreSQL DDL

- **OAuth2.1 + PKCE**: mandate high-entropy `code_verifier` (43–128 chars) and `S256` challenge; reject `plain`.
- **Dual-Timeout & RTR**: combine sliding inactivity (15–30m) with absolute session caps (8–24h); enforce single-use Refresh Token Rotation with token-family revocation on reuse; Redis JTI denylist with bounded TTL + user revocation epoch.
- **Transport & Worker Isolation**: set `HttpOnly`, `Secure`, `SameSite=Lax`, and `__Host-` cookie prefixes; reset request-scoped DI containers and isolate tenant context via `contextvars.ContextVar` / container flush hooks.
- **PostgreSQL Pooling & Zero-Downtime DDL**: Supavisor/PgBouncer transaction mode (`port 6543`) with `statement_cache_size=0`; pool size $\le (2 \times \text{CPU cores}) + \text{spindles}$; Neon Copy-on-Write ephemeral CI branches; non-bypass RLS with `set_config('app.current_tenant_id', ..., true)`; `EXPLAIN (ANALYZE, BUFFERS)` zero-spill verification; `SET lock_timeout = '2s'`, `CREATE INDEX CONCURRENTLY`, two-phase `NOT VALID` + `VALIDATE CONSTRAINT`.

---

### AI Governance, Observability, MCP, Structured Outputs & Durable Workflows

- **AI-Assisted Code Validation**: classify into `High` (auth/payments/migrations/PII — full manual + OWASP + domain + mutation check), `Medium` (business logic/integrations), `Low` (boilerplate + SAST), `None` (`not_ai_generated`); verify dependency age/SBOM/existence.
- **Observability-First**: instrument OTel spans on every DB query, external API, event publish, cache hit/miss, and migration (`row_count`, `duration`); name spans by business intent (`order.fulfillment.payment_gateway_call`); tail-based sample errors + `>P95` slow + canary traces; never leak PII.
- **MCP Tool Contracts & Structured Outputs**: JSON Schema source-of-truth (Zod/Pydantic), SemVer 2.0.0 versioning in `tools/list`, provider-native structured decoding (`response_format` / XGrammar / Outlines) + runtime schema re-validation (max 2 retries, never regex).
- **A2A Receiver & Durable AI Workflows**: verify Agent Cards, I/O/S/R/T contracts, and PDPs on incoming A2A requests; run long-running workflows (`>30s` or HITL) on Temporal or Cloudflare Workflows with deterministic step activities and workflow versioning.
