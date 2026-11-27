# Redis 7.4+ Lua Fencing Tokens, Sharded Hot Keys & Stampede Protection

Normative reference for `design-caching-and-locking`.

## 1. Fencing Token State Model

```
Worker A acquires lock  -> token = 41 -> pauses 35s (lease 30s expires)
Worker B acquires lock  -> token = 42 -> DB UPDATE ... WHERE fence_token < 42 (SUCCEEDS, sets fence=42)
Worker A wakes up       -> sends token=41 -> DB UPDATE ... WHERE fence_token < 41 (0 ROWS AFFECTED, REJECTED)
```

- Always separate **`noeviction`** Redis instance (locks, idempotency, JTI revocation) from **`allkeys-lfu`** Redis instance (read-through cache).

## 2. XFetch Probabilistic Early Expiration

Refresh cached values probabilistically before hard TTL $T_{\text{ttl}}$ ends:

$$t_{\text{now}} - \Delta \cdot \beta \cdot \ln(\text{rand}(0, 1]) \ge t_{\text{expiry}}$$

Where $\Delta$ is last recompute duration and $\beta \ge 1.0$ controls aggressiveness, preventing synchronized cache misses across replicas.

## 3. Hot-Key Sharding (Alipay 610k TPS Pattern)

Split single flash-sale SKU key `stock:{sku}` into $K$ shards (`stock:{sku}:0` .. `stock:{sku}:K-1`) hashed per request, backed by L1 in-memory read cache (50–250ms TTL) on storefront reads.
