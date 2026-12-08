# Data Engineer — Extended Lakehouse & OLAP Guide

> Reference companion to [`../data-engineer.md`](../data-engineer.md) preserving unabridged implementation details for Pillars 1–8.

## Pillars 1–4: Data Contracts, Iceberg v3/Delta 4.4, Orchestration & WAP

- **Pillar 1 (Shift-Left Data Contracts ODCS v3.2.0)**: Co-located `contracts/schemas/data-pipeline-spec.json`, CI producer gates (Gable/Soda Core), SemVer enforcement with 30-day deprecation notices, signed lineage.
- **Pillar 2 (Lakehouse Formats & REST Catalogs)**: Apache Iceberg v3 (1.11+/1.12) metadata-only evolution, Puffin RoaringBitmap Deletion Vectors (`<3%` read amplification), `spec_id` partition evolution, `VARIANT` type (Iceberg v4 remains roadmap only); Delta Lake 4.4 UniForm + Liquid Clustering; Iceberg REST Catalog (`If-None-Match`, `Idempotency-Key`, STS/IAM dynamic credential vending, `write.object-storage.enabled = true`).
- **Pillar 3 (Dagster SDA & Flink 2.3 CDC)**: `FreshnessPolicy`, `@asset_check`, `IcebergIOManager`; Flink 2.3 WAL/binlog CDC with `SchemaChangeEvent` propagation and distributed Iceberg sinks; Debezium Transactional Outbox + Redpanda C++ Seastar tiering.
- **Pillar 4 (Write-Audit-Publish)**: Isolated snapshot branch `wap_audit_<run_id>` audited in-process via DuckDB (`SET max_memory = '4GB'`, `<5s`) before atomic fast-forward publish to `main` and pruning.

## Pillars 5–8: Circuit Breakers, Semantic Gateways, FinOps & OLAP

- **Pillar 5 (DLQ & Mathematical Circuit Breaker)**: $Q_r = \left( \frac{N_{\text{quarantined}}}{N_{\text{total}}} \right) \times 100\%$; trip at $Q_r > 2.0\%$ when $N \ge 50$ discarding the WAP branch; emit 11-field DLQ quarantine envelope (`ERR_ODCS_SCHEMA_MISMATCH`, etc.) for deterministic replay.
- **Pillar 6 (Semantic Layer & FastMCP)**: Canonical dbt MetricFlow / Cube.js metrics solving chasm traps, plus sqlglot AST-validated FastMCP gateway (`SELECT`-only, `<= 3` joins, `<= 1000` rows, Show-The-Definition lineage).
- **Pillar 7 (FinOps & Zero-Trust Governance)**: PyIceberg / Spark 4.2+ `rewrite_data_files` (256MB), `rewrite_manifests`, `expire_snapshots` (7d TTL, 50-snapshot floor), `remove_orphan_files` (72h grace); auto-suspend `<= 60s`; cloud KMS AES-256; CLS/RLS/DDM, SHA-256 salted hashing, NHI auth, ASI06 vector sanitization, OpenLineage column facets.
- **Pillar 8 (OLAP Columnar Optimization)**: ClickHouse `MergeTree` sparse primary keys aligned to 8192-row granules (`index_granularity = 8192`), `< 1000` active partitions, `LowCardinality(String)` for `< 10,000` cardinalities, micro-batch flush `>= 10,000` rows / 1–5s (preventing clickhouse code 252 tiny parts), TTL cold storage tiering, and `EXPLAIN PIPELINE` / `EXPLAIN ESTIMATE`.
