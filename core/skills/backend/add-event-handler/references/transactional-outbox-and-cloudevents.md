# Transactional Outbox & CloudEvents 1.0 Specifications

Normative reference for `add-event-handler`: atomic dual-write elimination, `SKIP LOCKED` concurrent relay polling, CloudEvents 1.0 wire envelopes, and consumer idempotency.

## 1. Transactional Outbox Schema (PostgreSQL 18+)

```sql
CREATE TABLE outbox_events (
  id              UUID PRIMARY KEY,
  aggregate_type  TEXT NOT NULL,
  aggregate_id    TEXT NOT NULL,
  event_type      TEXT NOT NULL,
  specversion     TEXT NOT NULL DEFAULT '1.0',
  payload         JSONB NOT NULL,
  traceparent     TEXT,
  status          TEXT NOT NULL DEFAULT 'PENDING' CHECK (status IN ('PENDING','SENT','DLQ')),
  attempts        INT  NOT NULL DEFAULT 0,
  next_attempt_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
  created_at      TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE INDEX CONCURRENTLY idx_outbox_pending
  ON outbox_events (next_attempt_at, created_at)
  WHERE status = 'PENDING';
```

## 2. CloudEvents 1.0 Envelope Contract

Every published domain event MUST carry top-level CloudEvents 1.0 attributes and propagated W3C trace context:
- `specversion`: `"1.0"`
- `id`: immutable UUID v4/v7 (used as consumer deduplication key — never recomputed via content hash)
- `type`: reverse-DNS event identifier (e.g., `com.example.order.placed.v1`)
- `source`: producer service URI
- `time`: RFC 3339 UTC timestamp
- `traceparent`: propagated W3C Trace Context header
- `data`: schema-registered payload (JSON Schema / Avro / Protobuf)

## 3. Consumer Deduplication & DLQ Rules

- **Idempotency Store**: Record `(consumer_group, event_id)` inside the same database transaction as state updates, or use Redis `SET key 1 NX EX <ttl_seconds>` with outbox reconciliation.
- **Retry & DLQ Boundary**: Exponential full-jitter backoff up to `max_attempts = 8`; on permanent schema mismatch or exhausted retries, transition to `DLQ`, emit `otel.status_code=ERROR`, and alert when `outbox_dlq_count > 0`.
- **Forbidden Dual-Write Pattern**: Never invoke Kafka/NATS/RabbitMQ `Publish()` inside an open `BEGIN ... COMMIT` transaction.
