# System Design - Extended Patterns & Procedures

> Companion reference for `core/skills/platform/system-design/SKILL.md`

## Extended Suggested Process

### Step 1: Collect Inputs

Before designing, gather:
- NFRs from Technical Architect (ADRs) or Product Manager (feature briefs)
- traffic and load projections (current and forecast)
- service topology (what services exist and how they communicate)
- security requirements and data residency constraints
- cost envelope and budget constraints
- AI model specifications if inference infrastructure is in scope: model name/version, parameter count, quantization target, expected QPS, P99 latency target, context window length

### Step 2: Translate NFRs Into Measurable Targets

For each NFR, produce a specific, measurable engineering target:

| NFR (vague) | Engineering target (specific) |
|-------------|-------------------------------|
| "High availability" | 99.9% availability = max 8.7h downtime/year; RTO < 15min; RPO < 5min |
| "Fast response" | P99 API latency < 200ms at 1000 req/s peak load |
| "Handle growth" | Scale to 10x current traffic without design changes; scale to 100x with horizontal sharding |
| "Low cost AI inference" | < $0.005 per LLM request; token budget: 2K input + 500 output average |

Return NFRs to their source if a measurable target cannot be derived from available information.

### Step 3: Design System Topology

Specify each layer of the system:

**Compute layer:**
- instance types and sizing rationale
- replica count and autoscaling policy (scale-out trigger, scale-in threshold)
- placement strategy (availability zones, regions)

**Network layer:**
- VLAN/subnet segmentation
- load balancer type and configuration (L4 vs L7, health check intervals, session persistence)
- DNS strategy (TTL, health-check-aware failover)
- service mesh or direct connection decision

**Storage layer:**
- database type selection and sizing
- storage tier hierarchy (hot/warm/cold)
- replication and backup strategy
- retention policy

**Middleware layer:**
- message queue topology (Kafka partition strategy, consumer group design; or Redis Streams; or cloud-native alternatives)
- cache hierarchy (L1 in-process, L2 Redis/Memcached, L3 CDN)
- API gateway or service mesh configuration

**AI inference layer (when in scope):**
- GPU type, count, and allocation plan
- inference serving stack selection with configuration
- vector database selection and index parameters
- embedding pipeline design

### Step 4: Build Capacity Model

Produce a capacity model for every primary resource:

```
| Resource     | Current  | P95 (3mo) | P95 (12mo) | Headroom | Action trigger |
|--------------|----------|-----------|------------|----------|----------------|
| CPU (avg)    | 35%      | 52%       | 78%        | 22%      | Scale at 70%   |
| Memory       | 12 GB    | 18 GB     | 28 GB      | 4 GB     | Scale at 80%   |
| Storage      | 500 GB   | 750 GB    | 1.2 TB     | 300 GB   | Expand at 80%  |
| GPU VRAM     | 18 GB    | 22 GB     | 30 GB      | 10 GB    | Upgrade at 85% |
| Network egr. | 50 GB/d  | 75 GB/d   | 120 GB/d   | —        | Review at 2x   |
```

Derive forecasts from: current usage × growth rate (from traffic projections or business targets).

### Step 5: Document Trade-offs

For every significant design decision, record:
- what was chosen and why
- what alternatives were considered and rejected
- what trade-off was accepted (e.g., higher cost for lower latency; lower availability for simpler design)

### Step 6: Analyze Cross-Layer Impact

Before finalizing:
- trace each infrastructure decision to its second-order effects: "changing connection pool max from 50 to 200 enables higher concurrency but increases database memory pressure by ~4 GB"
- identify changes that affect multiple layers simultaneously
- flag any changes that require coordination with adjacent roles (DevOps for pipeline, SRE for SLO alignment, Security Engineer for security review)

### Step 7: Produce IaC and Deliverable

- author or update OpenTofu/Terraform modules, Ansible playbooks, or Kubernetes manifests for all infrastructure changes
- produce `contracts/schemas/system-design-spec.json` for machine-readable handoff when downstream roles need to consume the design
- produce a human-readable System Design Brief using the Output Template in `system-engineer.md`

## Related

- `core/skills/platform/performance-profiling/SKILL.md` — Benchmark and investigate performance bottlenecks after the design is implemented
- `core/skills/platform/debug-runtime-platform/SKILL.md` — Debug system-level issues at OS, network, and runtime layers
- `core/skills/product/plan-technical-delivery/SKILL.md` — Coordinate system design phases with the delivery timeline
- `core/skills/platform/add-telemetry-instrumentation/SKILL.md` — Define observability requirements for the system being designed
- `core/skills/ai/conduct-research/SKILL.md` — Technology selection research when infrastructure decisions require vendor evaluation
- `core/skills/security-data/security-audit/SKILL.md` — Security review of the infrastructure design before production apply
- `core/skills/platform/database-maintenance/SKILL.md` — Database-level investigation when storage design choices are being validated
- `core/skills/agent/architect-mcp-server/SKILL.md` — Architect enterprise MCP tool surfaces, streamable HTTP transport, and externalized state
- `core/skills/ai/decompose-agentic-system/SKILL.md` — Decompose massive multi-file systems into hierarchical DAG sub-agent execution scopes
- See [`references/cellular-topology-and-capacity-sizing.md`](references/cellular-topology-and-capacity-sizing.md) for combinatorial proofs, Go HRW router code, and worked GPU sizing examples.