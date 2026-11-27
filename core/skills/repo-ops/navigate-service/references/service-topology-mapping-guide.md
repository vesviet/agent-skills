# Service Topology Mapping Guide

Normative reference for `navigate-service`: rapid boundary discovery, entrypoint-to-persistence tracing, confirmed-facts vs assumptions separation, and secret redaction.

## 1. Six-Question Discovery Protocol

1. **Ownership**: Service root directory, package manifest, domain entities owned exclusively here.
2. **Entrypoints**: HTTP/gRPC routers, GraphQL resolvers, cron schedules, queue consumers, CLI commands, and OpenAPI/AsyncAPI specs.
3. **Domain Core**: Business rules, state machines, and invariants decoupled from transport and storage.
4. **Persistence & State**: Relational tables, migrations, Redis keys/Lua scripts, object storage buckets, outbox tables.
5. **External Dependencies**: Outbound service clients, payment/auth providers, emitted events, shared internal libraries.
6. **Runtime Context**: Health/readiness probes, feature flags, environment config names (names ONLY — zero secret values), and deployment manifests.

## 2. Anti-Hallucination & Security Rules

- **Verify AI Search Hits**: Never record a file path returned by natural-language search without reading the actual declaration in source.
- **Fact vs Assumption Boundary**: Separate `[CONFIRMED]` (verified line numbers/symbols) from `[ASSUMED / UNVERIFIED]` so downstream planning agents do not treat guesses as truth.
- **Zero Secret Leakage**: Classify PII/credential boundaries with `core/policies/data-classification.yaml` and emit variable names only.
