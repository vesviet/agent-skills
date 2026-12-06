---
name: design-caching-and-locking
description: Design distributed caching tiers, atomic Redis 7.4+ Lua fencing-token locks, cache-stampede protection (singleflight / XFetch), and hot-spot key mitigation without split-brain or race conditions. Use when building distributed locks, inventory reservations, rate limiters, session/JTI caches, or flash-sale hot-key pipelines.
version: 1.0.0
allowed-tools: ['read_file', 'write_file', 'edit_file', 'create_file', 'search_code', 'run_tests', 'run_linter', 'run_build', 'execute_command']
---

# Design Caching and Locking

Use this skill when implementing distributed locks, atomic Redis Lua state transitions, flash-sale hot-spot caching, or stampede-resistant cache invalidation.

## When to Use

- protecting inventory reservations, payment webhooks, or leader leases with Redis Lua fencing tokens
- eliminating thundering-herd cache stampedes via `singleflight` or probabilistic early expiration (XFetch)
- preventing Redis hot-key CPU saturation under flash-sale traffic (local L1 + sharded counters)
- storing security revocation state (JWT JTI denylists) with bounded TTLs and fail-closed policies

## Core Rules

- **Fencing Tokens Required on Distributed Locks**: Mutual-exclusion locks MUST issue a monotonically increasing fencing token (`INCR lock:fence:<resource>`) validated by downstream storage before committing writes — plain `SET NX PX` without storage fencing permits split-brain overwrites after GC/network pauses.
- **Lua Script Atomicity & Determinism**: Keep check-and-mutate operations inside one Redis Lua script (`EVALSHA`); avoid `TIME`, `RANDOMKEY`, `math.random`, and unbounded key scans (`KEYS *`).
- **Explicit TTL on Every Ephemeral Key**: Every lock, reservation, idempotency cache, and JTI denylist entry MUST specify an explicit finite TTL (`EX`/`PX`); never leave orphan locks without expiration.
- **Anti-Stampede Invalidation**: Guard cache-miss rebuilds with per-process `singleflight` coalescing + short jittered negative caching + early XFetch refresh before hard expiry.
- **Fail-Closed vs Fail-Open Separation**: Security revocation checks (`jti` denylist, rate limits on auth/payment) MUST fail closed if cache state is unreachable; read-through product caches may degrade cleanly to rate-limited DB replicas.

## Suggested Process

### 1. Classify Cache vs Lock Invariant
Determine consistency bar: eventual read cache (bounded staleness) vs linearizable state transition (fenced lock or atomic Lua reservation).

### 2. Design Keyspace, Shard Strategy & TTLs
Define deterministic key prefixes (`resv:{sku_id}`, `fence:{sku_id}`), compute memory budget ($N_{\text{keys}} \times (\text{key\_bytes} + \text{val\_bytes} + \text{overhead})$), and shard hot SKUs when single-shard ops exceed $50\text{k ops/s}$.

### 3. Implement Atomic Lua Transition & Storage Fencing
Write the Lua script in `examples/` or service repo, attach `EX`/`PEXPIRE` on every new key, return `[ok, fencing_token, remaining]`, and persist the `WHERE last_fence < $token` guard in SQL/storage. Run `verify_lua_atomicity.py` on Lua files before merging.

### 4. Verify Under Concurrency & Failover
Use skill: `write-tests`. Simulate parallel checkout bursts, expired lease takeover, and cache unavailability to verify zero oversell and fail-closed security behavior.

## Checklist

- [ ] distributed lock returns a monotonically increasing fencing token checked at downstream storage
- [ ] check-and-mutate executes inside one deterministic Redis Lua script (no `KEYS *`, `TIME`, or `math.random`)
- [ ] every lock, reservation, and denylist key enforces an explicit finite TTL (`EX` / `PX`)
- [ ] cache rebuild paths apply `singleflight` / XFetch stampede protection
- [ ] hot-spot traffic uses L1 LRU or sharded sub-keys with parity tests under concurrency

## Red Flags

| Rationalization Thought | Reality & Risk | Positive Corrective Action |
| :--- | :--- | :--- |
| "`GET` then `DECR` in app code is fast enough in Redis." | Concurrent requests interleave and oversell negative inventory under load. | Move check + decrement + TTL inside one atomic Lua script. |
| "`SET NX EX 30` is all we need for mutual exclusion." | Process pause > 30s lets stale holder overwrite newer lock holder's write. | Issue monotonic fencing token and enforce `fence >= current` in storage. |
| "Skip TTL on permanent deny keys or let eviction handle it." | Unbounded key growth exhausts Redis `maxmemory` and evicts active locks. | Set explicit TTL equal to token/reservation lifetime plus skew margin. |
| "Let all 5,000 misses query PostgreSQL directly when cache expires." | Stampede saturates DB connections and cascades into full outage. | Coalesce misses via `singleflight`, stagger TTL jitter, and pre-warm hot keys. |

## Output Contracts

When caching or locking alters cross-service contracts or rollout configuration, emit:

- **`contracts/schemas/implementation-result.json`** documenting Lua scripts, key prefixes, TTLs, and concurrency test results.

## Common Rationalizations

| Rationalization | Reality |
|---|---|
| "API contract can be implicit" | Implicit contracts cause drift; all interfaces must be validated and frozen (OpenAPI 3.1/JSON Schema/Protobuf). |
| "I'll write the tests after the implementation" | Red tests must exist in sandbox before green implementation (Gate 2). |
| "Database schema changes don't need migration scripts" | Expand-Contract pattern requires 3 phases: Expand → Migrate → Contract. |
| "This endpoint is simple, no auth needed" | All endpoints require auth boundary validation per action-boundaries.yaml. |
| "Performance optimization can wait" | Blast radius and regression risk matrix must be evaluated per slice. |

## Failure Modes

- **Split-brain stale writer**: lock expires during GC pause and stale worker writes anyway. Mitigation: validate monotonic fencing token inside DB conditional update.
- **Hot-key shard saturation**: single flash-sale SKU pins one Redis CPU core at 100%. Mitigation: L1 local micro-cache (50-200ms) + $K$-sharded counters.
- **Out-of-memory lock eviction**: cache bloat under `allkeys-lru` evicts active locks. Mitigation: separate Redis cluster/namespace (`noeviction`) for locks/idempotency vs `allkeys-lru` cache.

## Security Guardrails (OWASP ASI)

- **ASI02 Tool Misuse**: Lua scripts must never `cjson`/eval untrusted user strings into Redis commands.
- **ASI03 Identity & Privilege Abuse**: JTI denylists and session locks must fail closed when Redis is unreachable.
- **ASI05 RCE Guard**: validate numeric TTL/quantity arguments strictly as bounded integers before `EVALSHA`.

## Related Skills

- **add-api-endpoint**: Wire idempotency keys and rate limits at HTTP handlers
- **handle-checkout-flow**: Apply TTL reservations and ATP fencing during checkout
- **optimize-postgres**: Guard storage updates paired with distributed fencing tokens
- **write-tests**: Author concurrent race-condition verification suites
- Companion reference: [`references/redis-lua-fencing-and-stampede-specs.md`](references/redis-lua-fencing-and-stampede-specs.md)
- Companion example: [`examples/redis-lua-atomic-reservation-fencing.lua`](examples/redis-lua-atomic-reservation-fencing.lua)