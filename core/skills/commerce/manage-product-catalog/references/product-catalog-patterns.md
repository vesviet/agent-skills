# Manage Product Catalog - Extended Patterns & Procedures

> Companion reference for `core/skills/commerce/manage-product-catalog/SKILL.md`

## 2026 Catalog Architecture Patterns (Extended)

### Semantic Vector Search Layer (Production Standard)
- **Embeddings**: `text-embedding-3-large` or Cohere `embed-v4` on write/update
- **Storage**: `pgvector` (PostgreSQL) or Pinecone
- **Hybrid Fusion**: BM25 + dense vector via Reciprocal Rank Fusion (RRF)

### AI Content Governance Pipeline (Mandatory)
- **Review Gate**: Human review REQUIRED before `published` status
- **Audit Metadata**: `generated_by`, `reviewed_by`, `generated_at`, `generation_model`
- **Brand Voice Validation**: Automated banned words, claim accuracy, brand guidelines checks
- **Draft Status**: Unreviewed AI output = `draft` (never `published`)

### Event-Sourced Inventory
- **Publish Mutations**: Inventory adjustments/reservations → Kafka/Cloudflare Queues immediately
- **Consumers**: Search indexes, fulfillment dispatchers, AI shopping agents
- **No DB Locking**: Eventual consistency via event stream
- **CDC Alternative**: Debezium for database → Kafka

### Knowledge Graph + GraphRAG
- **Graph DBs**: Neo4j, Neptune, TigerGraph, Memgraph for recommendations, compatibility, bundles
- **GraphRAG Pattern**: Structured subgraphs → LLM chains for grounded recommendations
- **Entity Resolution**: Validated against labels, CDC from Salesforce/Jira/GitHub/ServiceNow/SQL via Kafka/Airbyte
- **Pydantic Schema Enforcement**: All entities/relations/LLM outputs validated — drift fails in CI
- **Cited Reasoning**: GraphCypherQAChain for NL → Cypher → structured results + Qdrant vectors → cited output

### Vietnam Seller Verification (Decree 248/2026)
- Seller verification gate before product publish (effective July 1, 2026)
- Platform obligations: service standards, pricing, promotions, complaints
- Electronic ID verification for sellers/livestreamers from Jan 1, 2027

## Extended Suggested Process

### 1. Define the Product Data Model

Clarify before building:
- what are the product types (simple, configurable/variant, bundle, digital)?
- which attributes are shared across variants (description, images) vs variant-specific (price, SKU, weight, stock)?
- what category taxonomy structure is required (flat list, nested tree)?
- what pricing model applies (fixed, tiered, time-limited sale)?

### 2. Implement Product and Variant Structure

- Create a `Product` entity with shared fields: name, description, slug, images, category, status
- Create a `ProductVariant` entity with: SKU, price, compare-at price, weight, stock quantity, and attribute options (e.g., `size: M`, `color: blue`)
- Enforce uniqueness constraint on SKU at the database level
- Generate URL-friendly slugs from product names; ensure uniqueness

### 3. Implement Inventory Management

- Store `quantity_on_hand` per variant — never per product
- Implement `reserve_stock(variant_id, qty)` and `release_stock(variant_id, qty)` as atomic transactions
- Expose `is_in_stock` as a computed property: `quantity_on_hand - reserved_quantity > 0`
- Implement a low-stock threshold alert mechanism for operations teams

### 4. Implement Pricing and Promotions Support

- Store `price` and `compare_at_price` (strike-through) separately to support sale display
- Support scheduled price changes with `effective_from` and `effective_until` timestamps
- Never compute price purely on the client side; always resolve from the server

### 5. Implement Multi-channel Sync (when applicable)

- If syncing from an external source (POS, ERP, supplier feed), treat the external system as source of truth
- Implement idempotent upsert by SKU to safely re-run sync without duplicating products
- Log sync runs with counts of created, updated, and failed records

## Related

- `core/skills/commerce/handle-checkout-flow/SKILL.md` — Consumes product and stock data during checkout
- `core/skills/commerce/manage-order-fulfillment/SKILL.md` — Decrements inventory when an order ships
- `core/skills/backend/build-data-pipeline/SKILL.md` — Synchronize product data from ERP, supplier feeds, or PIM systems
- `core/skills/backend/add-api-endpoint/SKILL.md` — Expose catalog CRUD endpoints for admin and storefront consumers
- `core/skills/platform/database-maintenance/SKILL.md` — Maintain catalog indexes and handle bulk data operations
- Companion reference: `references/semantic-vector-catalog-and-graphrag.md`
- Companion example: `examples/hybrid-search-and-governance-pipeline.ts`