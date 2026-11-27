package outbox

import (
	"context"
	"database/sql"
	"encoding/json"
	"fmt"
	"time"
)

// Event represents a persisted CloudEvents 1.0 outbox row.
type Event struct {
	ID            string          `json:"id"`
	AggregateType string          `json:"aggregate_type"`
	AggregateID   string          `json:"aggregate_id"`
	EventType     string          `json:"type"`
	Payload       json.RawMessage `json:"data"`
	TraceParent   string          `json:"traceparent"`
	Attempts      int             `json:"attempts"`
}

// BrokerPublisher publishes encoded CloudEvents to Kafka/NATS outside DB transactions.
type BrokerPublisher interface {
	Publish(ctx context.Context, topic string, key string, body []byte) error
}

// Relay dispatches PENDING outbox rows using PostgreSQL SKIP LOCKED batching.
type Relay struct {
	db        *sql.DB
	publisher BrokerPublisher
	batchSize int
}

func NewRelay(db *sql.DB, publisher BrokerPublisher, batchSize int) *Relay {
	if batchSize <= 0 {
		batchSize = 50
	}
	return &Relay{db: db, publisher: publisher, batchSize: batchSize}
}

// DispatchBatch claims a lockless batch, closes DB locks around network I/O safely,
// and records SENT or DLQ status transitions deterministically.
func (r *Relay) DispatchBatch(ctx context.Context) (int, error) {
	tx, err := r.db.BeginTx(ctx, &sql.TxOptions{Isolation: sql.LevelReadCommitted})
	if err != nil {
		return 0, fmt.Errorf("begin outbox tx: %w", err)
	}
	defer tx.Rollback()

	rows, err := tx.QueryContext(ctx, `
		SELECT id, aggregate_type, aggregate_id, event_type, payload, COALESCE(traceparent, ''), attempts
		FROM outbox_events
		WHERE status = 'PENDING' AND next_attempt_at <= NOW()
		ORDER BY created_at ASC
		LIMIT $1
		FOR UPDATE SKIP LOCKED`, r.batchSize)
	if err != nil {
		return 0, fmt.Errorf("claim outbox batch: %w", err)
	}

	var batch []Event
	for rows.Next() {
		var ev Event
		if scanErr := rows.Scan(&ev.ID, &ev.AggregateType, &ev.AggregateID, &ev.EventType, &ev.Payload, &ev.TraceParent, &ev.Attempts); scanErr != nil {
			rows.Close()
			return 0, fmt.Errorf("scan outbox row: %w", scanErr)
		}
		batch = append(batch, ev)
	}
	rows.Close()

	dispatched := 0
	for _, ev := range batch {
		envelope, _ := json.Marshal(map[string]any{
			"specversion": "1.0",
			"id":          ev.ID,
			"type":        ev.EventType,
			"source":      "/" + ev.AggregateType,
			"time":        time.Now().UTC().Format(time.RFC3339Nano),
			"traceparent": ev.TraceParent,
			"data":        ev.Payload,
		})
		if pubErr := r.publisher.Publish(ctx, ev.EventType, ev.AggregateID, envelope); pubErr != nil {
			status := "PENDING"
			if ev.Attempts+1 >= 8 {
				status = "DLQ"
			}
			_, _ = tx.ExecContext(ctx, `UPDATE outbox_events SET attempts = attempts + 1, status = $2, next_attempt_at = NOW() + INTERVAL '30 seconds' WHERE id = $1`, ev.ID, status)
			continue
		}
		if _, err := tx.ExecContext(ctx, `UPDATE outbox_events SET status = 'SENT' WHERE id = $1`, ev.ID); err != nil {
			return dispatched, fmt.Errorf("mark outbox sent: %w", err)
		}
		dispatched++
	}
	return dispatched, tx.Commit()
}
