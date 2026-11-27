# Service Boundary Map Example: `billing-service`

## 1. Confirmed Facts (`[CONFIRMED]`)
- **Service Purpose**: Owns invoice issuance, tax snapshots, and ledger settlement state.
- **HTTP Entrypoints**: `internal/server/http.go` -> `POST /v1/invoices`, `GET /v1/invoices/{id}`, `GET /healthz`.
- **Event Consumers**: `internal/worker/payment_consumer.go` (`com.example.payment.settled.v1`, idempotent on `event.id`).
- **Core Domain Logic**: `internal/biz/invoice_usecase.go` (enforces `draft -> issued -> paid` state transitions inside `InTx`).
- **Persistence**: PostgreSQL tables `invoices`, `invoice_lines`, `outbox_events` (`migrations/0004_invoices.sql`); Redis key prefix `invoice:lock:*` (`TTL 30s`).
- **Outbound Dependencies**: Tax calculation gRPC client (`internal/data/tax_client.go`, `timeout=2000ms`), Kafka outbox topic `billing.events.v1`.
- **Configuration Keys**: `DB_POOL_DSN`, `TAX_GRPC_ADDR`, `SIGNING_KEY_SECRET_REF` (values omitted per `data-classification.yaml`).

## 2. Assumptions & Open Questions (`[UNVERIFIED]`)
- **Open Question**: Whether `legacy-cron/nightly_reconcile.sh` still runs against production replica or was retired in v2.4.
- **Blast Radius Note**: Renaming JSON fields in `GET /v1/invoices/{id}` impacts `frontend-portal` and `pdf-renderer-worker`.
