-- KEYS[1] = stock key (e.g., inv:stock:{sku_123})
-- KEYS[2] = reservation hash/key (e.g., inv:hold:{order_456})
-- KEYS[3] = monotonic fence sequence key (e.g., inv:fence:{sku_123})
-- ARGV[1] = requested quantity (> 0)
-- ARGV[2] = hold TTL seconds (> 0)
-- Returns: {status_code (1=OK, 0=INSUFFICIENT, -1=ALREADY_HELD), fence_token, remaining_stock}

local qty = tonumber(ARGV[1])
local ttl = tonumber(ARGV[2])

if not qty or qty <= 0 or not ttl or ttl <= 0 then
  return redis.error_reply("INVALID_ARGS: qty and ttl must be positive integers")
end

if redis.call("EXISTS", KEYS[2]) == 1 then
  local existing_fence = tonumber(redis.call("GET", KEYS[2])) or 0
  local rem = tonumber(redis.call("GET", KEYS[1])) or 0
  return { -1, existing_fence, rem }
end

local available = tonumber(redis.call("GET", KEYS[1])) or 0
if available < qty then
  return { 0, 0, available }
end

local remaining = redis.call("DECRBY", KEYS[1], qty)
local fence_token = redis.call("INCR", KEYS[3])
redis.call("SET", KEYS[2], tostring(fence_token), "EX", ttl)

return { 1, fence_token, remaining }
