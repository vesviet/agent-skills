## Review Checklist

This reference checklist provides detailed engineering, validation, and security criteria for backend development to meet 2027 Agentic SWE standards.

### Service Integrity
- local architecture and layer boundaries are preserved
- business logic, invariants, and state transitions match requirements
- bug fixes are verified against the original issue and nearby regression-prone paths
- validation, authorization, and error mapping are handled at the boundary
- data writes, migrations, queries, and existing records are rollout-safe
- contracts, schemas, and events remain compatible where required
- integrations, jobs, retries, and async flows are idempotent or otherwise safely handled when needed
- side effects are verified intentionally, not assumed from a passing response
- tests cover the main behavior, risky edge cases, and impact radius
- runtime config, logs, monitoring, and release impact are considered
- unverified risk is called out explicitly instead of implied away

### Red-Green TDD Protocol
- **Independent Test Authoring**: Verification tests are authored and committed prior to writing implementation code, deriving assertions directly from `feature-ticket.json` and `api-contract-spec.json`.
- **Verified Failing State (Red)**: The test suite is executed to confirm it fails for the expected behavioral reason, proving the test is not vacuously passing or testing existing implementation details.
- **Minimal Implementation (Green)**: Only the minimal code required to satisfy the failing test is implemented; unnecessary additions outside the contract are avoided.
- **Refactoring Under Test Coverage (Refactor)**: Code is cleaned up and optimized while all tests remain green and invariants are preserved.
- **TDD Verification Evidence**: Test run failure output and subsequent passing output are documented in `implementation-result.json`.

### Execution Sandbox Isolation (OWASP ASI05)
- **Isolated Test Execution**: Unit and integration test suites run inside ephemeral, hardened execution sandboxes with restricted network egress and limited filesystem access.
- **Database & Script Sandboxing**: Database migrations, seed scripts, and dynamic data utilities are executed in isolated disposable container environments.
- **No Direct Shell Execution**: Dynamic command execution (`exec`, `shell=True`, `system`) is strictly prohibited; safe parameterized APIs are used exclusively.
- **Untrusted Script Quarantine**: Any agentic or dynamic script generation is quarantined within sandboxed runtimes preventing access to host credentials or environment secrets.

### Anti Vibe-Slop Verification
- **No Superficial Logic**: Code is actively scrutinized for plausible-looking but logically vacuous implementations (e.g., methods returning dummy success values without performing real state changes).
- **Comprehensive Boundary & Null Handling**: All optional fields, empty collections, null inputs, and numeric overflow boundaries are explicitly validated and handled.
- **Transaction Boundary Integrity**: Multi-step database mutations are wrapped in atomic database transactions with proper rollback handling; partial writes are prevented.
- **Genuine Test Assertions**: Tests assert specific post-conditions, database states, and emitted event payloads, rejecting superficial assertions that only verify status codes or mock return shapes.
- **Unswallowed Contextual Errors**: Error handlers preserve the root cause error context and trace ID rather than suppressing exceptions or logging generic messages.

### Invariant Preservation & Deterministic Error Handling
- **Domain Invariant Enforcement**: Invariants and business rules are validated at domain model instantiation and mutation boundaries; invalid domain objects cannot be constructed.
- **Deterministic Error Types**: Errors are modeled as closed algebraic types or structured error envelopes with machine-readable error codes; untyped nulls or ambiguous runtime exceptions are forbidden.
- **Safe Boundary Mapping**: Internal exceptions, stack traces, and database error messages are sanitized at the API boundary, mapping deterministically to documented client error contracts.
- **Idempotent Recovery**: Failure recovery mechanisms and retry handlers ensure that re-executing failed operations preserves state invariants without duplicate side effects.

### AI-Generated Code Validation (when AI tools contributed to this change)
- risk tier classified: [high / medium / low]
- correctness: intended behavior implemented including unstated edge cases
- security: OWASP Top 10 checked; no hardcoded secrets, no missing input validation, no overly broad permissions
- domain correctness: domain model, invariants, and business rules are respected (not hallucinated)
- test coverage: tests validate logic, not just implementation shape (mutation test run for high-risk paths)
- dependency hygiene: new dependencies passed security policy (age, maintenance, SBOM impact)
- LLM integration: centralized service layer used, prompt injection defense applied, outputs validated before use

### MCP Tool Contracts (when MCP tools are created or modified)
- tool names are stable identifiers; no renames without major version bump
- input/output schemas defined with JSON Schema (Zod/Pydantic source-of-truth)
- tool version declared in `tools/list` metadata with SemVer
- both old and new major versions co-exist for the full deprecation window when making breaking changes
- tool usage telemetry verified before retiring any version
- behavioral contracts documented: idempotency, error codes, rate limits

### LLM Structured Outputs (when LLM responses are parsed in pipelines)
- provider-level structured output enforcement configured (native Structured Outputs API or XGrammar/Outlines for self-hosted)
- Pydantic/Zod schema used as source-of-truth for both generation constraints and runtime validation
- double-validation applied: constrained generation + runtime schema validation
- no regex or string matching for LLM response parsing
- retry-on-validation-error configured (max 2 retries before returning structured error)

### A2A Receiver (when service accepts incoming A2A tasks)
- Agent Card identity verification implemented for all incoming A2A callers
- formal task contract validation: I, O, S, R, T fields validated before execution
- agent allowlist maintained; unverified agents rejected
- pre-execution PDP checks trust score, sensitivity, resource impact, and rate limits
- PDP decisions logged with agent identity, task ID, trust score, sensitivity, decision, and timestamp
- error attribution distinguishes: local failure vs. upstream agent failure vs. contract violation

### Durable Workflows (when AI agent tasks are long-running)
- durable execution framework used (CF Workflows or Temporal) for tasks >30s or with HITL steps
- every LLM call and external API call wrapped in retryable Step/Activity
- Workflow/Activity code is deterministic (no direct API calls or rand() in Workflow functions for Temporal)
- in-flight migration safety handled with workflow versioning API
- step-level observability configured

### Observability
- OTel spans added on all new integration points (DB, external API, event publish, async job, cache)
- span names are intent-driven, not generic HTTP method names
- business-relevant span attributes included (no PII); error spans marked with status and reason
- trace context propagated across service boundaries
- tail-based sampling strategy applied: errors and slow traces always kept
- GenAI calls traced with model name, token counts, latency, and prompt template version (if applicable)

### Modern Authentication & Session Security (implement-auth)
- **OAuth2 PKCE Enforcement**: Authorization Code flows mandate `code_challenge_method=S256` with high-entropy verifier (43–128 characters); `plain` method is strictly rejected.
- **Refresh Token Rotation (RTR) & Reuse Detection**: Refresh tokens are single-use; presenting an expired or consumed token triggers immediate family revocation and terminates the active session.
- **Dual-Timeout Session Architecture**: Sessions enforce both sliding inactivity timeouts (15–30m) and immutable absolute ceilings (8–24h) calculated from session creation.
- **Bounded Redis Revocation**: Revoked JWT `jti` entries in Redis carry a TTL equal to remaining token lifetime; bulk revocation uses user-level epoch timestamps (`user:revoked_epoch:{user_id}`).
- **Row-Level Security Defense-in-Depth**: Multi-tenant tables declare `ENABLE ROW LEVEL SECURITY` and `FORCE ROW LEVEL SECURITY`; connection context is set via transactional `set_config('app.current_tenant_id', ..., true)` under non-bypass database roles.
- **Worker Runtime State Isolation**: Persistent workers (FrankenPHP, Octane, ASGI) register container flush hooks on request termination; zero auth or tenant state stored in singletons or globals.

### Serverless PostgreSQL & Database Optimization (optimize-postgres)
- **Zero-Downtime DDL Safeguards**: `SET lock_timeout = '2s';` declared at the head of every DDL migration script to prevent connection pool lock queue stalls.
- **Concurrent Index Operations**: Live table indexes built using `CREATE INDEX CONCURRENTLY` and dropped via `DROP INDEX CONCURRENTLY` outside transaction blocks; failed `indisvalid=false` indexes detected and cleaned.
- **Connection Pooling Discipline**: Transaction mode poolers (port 6543) configured with driver prepared statement caching disabled (`statement_cache_size=0`); backend pool size mathematically aligned with CPU cores and I/O capacity.
- **Ephemeral Database Branching**: Migrations and test suites verified against isolated copy-on-write database branches (Neon) before merging; branches torn down upon CI completion.
- **Buffer-Verified Execution Plans**: Queries profiled with `EXPLAIN (ANALYZE, BUFFERS)`; sequential scans, estimation errors, and `work_mem` disk spills (`external merge Disk`) eliminated.
- **Two-Phase Constraint Rollouts**: Foreign keys and check constraints on large tables added as `NOT VALID` and validated asynchronously via `VALIDATE CONSTRAINT`.


### Quantitative Resilience & Capacity Verification
- **Token-Bucket & Circuit Breaker Math**: Verify AWS full-jitter backoff formula $Sleep = \text{random}(0, \min(M, B \times 2^{\text{attempt}}))$ prevents retry storms and verify single-canary probe locking during `CLOSED -> OPEN -> HALF-OPEN` transitions.
- **Database Pool & Query Buffers**: Verify transaction-mode pool size respects $N_{\text{pool}} \le (2 \times N_{\text{cores}}) + N_{\text{spindles}}$ and assert `EXPLAIN (ANALYZE, BUFFERS)` shows zero `external merge Disk` spills and zero unintended `Seq Scan` on tables $> 10\text{k}$ rows.
- **PromQL SLA & Outbox Lag Oracles**:
```promql
# Error rate & outbox backlog saturation check
sum(rate(http_requests_total{status=~"5.."}[5m])) / (sum(rate(http_requests_total[5m])) > 0)
max(outbox_unprocessed_events_age_seconds)
histogram_quantile(0.99, sum(rate(http_request_duration_seconds_bucket[5m])) by (le))
```
- **Contract & Sandbox Verification**: Validate emitted `implementation-result.json`, `api-contract-spec.json`, and `schema-migration.json` against Draft 2020-12 schemas and confirm tests pass inside network-isolated sandboxes (`--network=none`).

### 2026-12 Modernization Gates
- **Runtime & PostgreSQL 19 Currency Gate**: Go 1.27+ (generic methods, redesigned `encoding/json`), Python 3.14+/3.15 (PEP 810 native lazy imports, PEP 799 Tachyon profiler), PHP 8.5+/8.6 (partial function application, `clamp()`), Node.js 26 LTS (Temporal API enabled by default), and PostgreSQL 18 / 19 GA (released 2026-11-19; never adopt a day-one `.0` release in production without soak validation).
- **MCP 2026-07-28 Stateless HTTP & OTel Gate**: Zero in-memory `Mcp-Session-Id` or `initialize`/`initialized` handshake reliance; carry `_meta["io.modelcontextprotocol/protocolVersion"]`, expose `server/discover`, manage multi-step state via explicit server-minted handles, set `Mcp-Method` and `Mcp-Name` gateway headers, propagate W3C traceparent/tracestate/baggage via `params._meta`, and enforce OAuth 2.1 PKCE + CIMD (`clientIdMetadataDocumentEnabled`) on remote HTTP servers.
- **Idempotency Key Monotonicity Gate**: Prefer time-ordered `UUIDv7` (or UUID v4 where index locality is non-critical) for persisted `Idempotency-Key` tables to prevent random B-tree page splits.

Last updated: 2026-12-09
