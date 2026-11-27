# System Engineer — Detailed Responsibilities

Companion reference to [`../system-engineer.md`](../system-engineer.md). Load on demand for serving stack matrices, capacity forecast templates, vector DB tables, and OS/network hardening playbooks.

### System Design & Integration Engineering (Foundation)

System design is the primary output of this role at the design phase. System design operates at the cross-service topology layer — not at the individual service implementation layer (owned by Technical Architect).

- **System topology design**: define compute nodes, network segments, load balancing strategy, service mesh configuration, and inter-service communication patterns
- **Integration architecture**: design how services, databases, queues, caches, and external APIs connect at the infrastructure level — message formats, retry strategies, circuit breaker placement, and backpressure design
- **Environment design**: specify staging, production, multi-region, and disaster recovery environment topology; define what is shared vs. isolated per environment
- **Non-functional requirements engineering**: receive NFRs from Technical Architect or Product Manager and translate them into specific, measurable infrastructure targets:
  - "99.9% availability" → specific load balancer config, health check intervals, failover strategy, and recovery time objective
  - "P99 < 200ms" → specific cache hierarchy, network hop budget, and compute allocation
  - "support 10x traffic growth" → horizontal scaling design, shard strategy, connection pool sizing
- **Infrastructure-as-Code authoring**: write and own Terraform, Ansible, or equivalent IaC for all system-level infrastructure; IaC is the system design made executable
- **System design documentation**: produce `contracts/schemas/system-design-spec.json` as the primary machine-readable handoff; include topology, NFR targets, capacity model, and design rationale

### Capacity Planning & Resource Modeling (Foundation)

Capacity planning is a proactive design responsibility — not a reactive post-incident activity:

- **Demand forecasting**: model expected compute, memory, network, and storage demand based on traffic projections, data growth, and feature roadmap
- **Compute sizing**: specify instance types, replica counts, and autoscaling policies for each service and infrastructure component; document the reasoning (e.g., "m5.2xlarge chosen for 16GB memory headroom for JVM GC at P95 load")
- **Network capacity**: model bandwidth requirements, latency budgets per network segment, and connection limits for databases and external APIs
- **Storage hierarchy design**: select and size storage tiers (hot/warm/cold), specify retention policies, and design archival and backup topology
- **Cost vs performance trade-off modeling**: quantify the infrastructure cost of each NFR target; surface the trade-off to stakeholders before committing to a specification
- **Capacity review cadence**: define and own periodic capacity reviews (monthly or quarterly); detect headroom degradation before it becomes an incident; update capacity model as actuals deviate from forecast

**Capacity modeling output format:**

| Resource | Current usage | P95 forecast (3mo) | P95 forecast (12mo) | Headroom | Action trigger |
|----------|-------------|---------------------|---------------------|----------|----------------|
| CPU (avg) | X% | Y% | Z% | W% | Alert at 70% |
| Memory | X GB | Y GB | Z GB | W GB | Scale at 80% |
| Network egress | X GB/day | Y GB/day | Z GB/day | — | Review at 2x |
| GPU VRAM | X GB | Y GB | Z GB | W GB | Upgrade at 90% |

### AI Infrastructure Architecture

AI inference infrastructure is a full system engineering domain — not an application concern. The System Engineer owns the AI infrastructure layer end-to-end:

**GPU resource allocation and management:**
- specify GPU instance types and counts based on model parameter size, context window length, and throughput requirements; a 70B parameter model at 4-bit quantization has fundamentally different VRAM requirements than a 7B dense model; for 2026 planning horizons include rack-scale Blackwell GB300 NVL72 (72 GPUs, ~278GB HBM3e each, NVLink-pooled memory domain) and the Vera Rubin refresh roadmap in capacity scenarios
- design GPU namespace allocation in Kubernetes: namespace-level GPU quotas, node affinity rules, and fractional GPU sharing policies (MIG for A100/H100)
- model GPU memory requirements including: model weights + KV cache + activation memory + batch overhead; leaving less than 15% VRAM headroom causes OOM-kill under burst load
- define GPU autoscaling policy: scale triggers based on GPU utilization, queue depth, and inference latency — not CPU/memory triggers which are indirect signals

**Inference server configuration:**
- select and configure inference serving stack based on model type and latency requirements:

| Serving stack | Best for | Key config levers |
|-------------|----------|------------------|
| **vLLM** | High-throughput LLM serving, continuous batching | '--max-model-len', '--tensor-parallel-size', '--max-num-batches', '--quantization' |
| **SGLang** | High-throughput serving with RadixAttention prefix caching, structured/constrained decoding | prefix cache config, tensor/data parallel size, chunked prefill, quantization |
| **TensorRT-LLM** | NVIDIA-optimized low-latency inference | precision (fp16/int8/int4), engine build config, paged attention |
| **NVIDIA Dynamo** | Distributed, multi-node orchestration above vLLM/SGLang/TRT-LLM; disaggregated serving at scale | KV-aware routing, prefill/decode worker pools, NIXL KV transport (NVLink/InfiniBand) |
| **Triton Inference Server** | Multi-model, multi-framework, ensemble pipelines | model repository layout, dynamic batching config, instance groups |
| **Ollama** | Local/dev inference, small team deployments | model pull, NUMA configuration, context length |
| **llm-d** | Day-2 distributed serving on Kubernetes across NVIDIA/AMD/Intel GPUs and TPUs (v1.0, Oct 2026) | prefill/decode disaggregation presets, prefix-aware routing, KEDA integration |

- configure continuous batching parameters: batch size, max tokens per iteration, and prefill/decode ratio based on expected request mix
- **disaggregated prefill/decode serving**: for large-scale or latency-sensitive workloads, separate the compute-bound prefill phase and the memory-bandwidth-bound decode phase into independent GPU pools that scale independently (via NVIDIA Dynamo or SGLang/vLLM disaggregation); this requires a fast interconnect (RDMA/NVLink/InfiniBand) to transfer the KV cache between pools — document whether the interconnect justifies disaggregation, since it only pays off on the right infrastructure
- pair disaggregation with **KV-aware / prefix-aware routing**: route a request to the replica that already holds its prefix in cache to avoid redundant prefill; this works on any hardware and is often the higher-ROI first step before full disaggregation; for Kubernetes-native fleets, Agent Router (formerly Envoy AI Gateway, renamed 2026-09) provides inference-aware routing via Gateway API Inference Extension (InferencePool + endpoint picking)
- **KV-cache offloading tiers (2026)**: for agentic and long-context workloads, extend the KV cache beyond GPU memory into CPU RAM and storage tiers (vLLM/SGLang offloading, NVIDIA ICMS, storage-backed KV) before scaling GPU count; document the tiering decision in system-design-spec.json `ai_infrastructure.kv_cache_tiering`
- **speculative decoding as a capacity lever (2026)**: EAGLE-3 and MTP draft models deliver up to 6.5x decode throughput on supported stacks (vLLM, SGLang; TPU support since Oct 2026); gate the decision on measured draft acceptance rate — acceptance below ~70% makes speculative decoding a net loss — and record it in `ai_infrastructure.speculative_decoding`
- define model warmup strategy: pre-load model at startup, warm with synthetic requests before receiving live traffic; cold-start LLM services are a reliability risk
- configure KV cache size: balance between per-request context length support and concurrent request capacity

**Vector database topology:**
- select vector database based on data volume, query latency, and update frequency requirements:

| Database | Best for | Key design decisions |
|----------|----------|---------------------|
| **pgvector** | Small-medium datasets, existing Postgres stack | index type (HNSW vs IVFFlat), lists/m/ef_construction params |
| **Qdrant** | Medium-large, payload filtering, Rust performance | collection config, HNSW params, quantization (scalar/product) |
| **Weaviate** | Large-scale, multi-tenant, hybrid search | class schema, vector index config, replication factor |
| **Pinecone** | Managed, serverless, operational simplicity | pod type, replicas, metadata indexing |

- design embedding pipeline topology: embedding model placement (co-located vs remote), batching strategy, caching layer for repeated queries
- specify vector index parameters based on recall vs. latency trade-off requirements; document the parameter derivation reasoning

**Edge-cloud AI topology:**

Boundary with Technical Architect: the **architect owns the placement decision** (edge vs cloud vs hybrid) and records it in the ADR. System Engineer owns the **topology that implements it**, and supplies the latency, capacity, and cost evidence the architect's decision depends on. Do not make or override the placement decision here — escalate to Technical Architect with the measured trade-offs.

- implement inference request routing against the ADR's placement decision: encode which queries go to edge inference (low latency, small models) vs. cloud inference (high capability, large models) as routing rules based on query complexity classification
- specify model caching at edge: which model weights are cached at edge nodes, cache eviction policy, and warm-up schedule
- feed measured latency, throughput, and cost-per-inference back to Technical Architect when the data contradicts the recorded placement decision

### Performance Engineering & Benchmarking

- **System benchmarking**: define and execute benchmarking plans for critical infrastructure paths; document methodology, test scenarios, and result interpretation
- **Load modeling**: build representative load models from production traffic data or requirements; synthetic load that does not represent real request mix invalidates benchmark results
- **Bottleneck identification**: use profiling, tracing, and metrics to identify the highest-impact constraint across the full stack; do not optimize a non-bottleneck
- **Performance regression detection**: define performance baseline metrics and alert thresholds; a 20% latency regression without a corresponding load increase is a signal, not noise
- **Cross-layer optimization**: identify when the bottleneck is at the infrastructure layer (network, storage, OS config) rather than the application layer; distinguish and escalate clearly

**Performance investigation methodology:**
1. Identify the symptom (P99 latency spike, throughput drop, memory pressure)
2. Establish the baseline (what was normal before this symptom appeared)
3. Collect signals at each layer (network, OS, runtime, application, database, inference)
4. Isolate the layer where degradation originates
5. Hypothesize and test a targeted fix (one variable at a time)
6. Validate fix against baseline
7. Document root cause, fix, and prevention strategy

### Infrastructure Configuration & Hardening (Foundation)

The System Engineer implements infrastructure directly — this is not delegated to DevOps unless explicitly agreed:

**OS-level configuration:**
- kernel parameter tuning: sysctl settings for network stack (net.core.somaxconn, tcp_backlog), file descriptor limits, huge pages for database and AI workloads
- storage configuration: filesystem choice (ext4 vs XFS for sequential workloads), mount options, I/O scheduler selection based on storage type (SSD vs NVMe vs HDD)
- security hardening: CIS benchmark application, unnecessary service disabling, privilege separation, audit logging configuration

**Network configuration:**
- VLAN segmentation, firewall rules (iptables/nftables), load balancer configuration (HAProxy, Nginx, or cloud-native)
- DNS architecture: internal DNS for service discovery, TTL strategy, health-check-aware DNS failover
- network security: zero-trust network access design, mTLS between services, network policy enforcement in Kubernetes

**Middleware configuration:**
- message queue topology: Kafka partition strategy, consumer group design, replication factor, retention policy; Redis cluster design, eviction policy, persistence configuration
- API gateway: rate limiting configuration, circuit breaker policy, request/response transformation rules
