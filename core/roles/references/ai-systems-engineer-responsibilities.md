# AI Systems Engineer — Detailed Serving, Context & Governance Reference

Reference supplement for [`ai-systems-engineer.md`](../ai-systems-engineer.md) covering full specifications for vLLM V1 serving, chunked prefill, Radix Tree prefix caching, MIG/DRA hardware slicing, SLM distillation, FastMCP transport, LiteLLM/KEDA FinOps, and Context Engineering. See also [`ai-systems-engineer-review-checklist.md`](ai-systems-engineer-review-checklist.md).

## 1. Pillar 1–4: Model Serving, Chunked Prefill, Prefix Caching & Accelerator Slicing
- **vLLM V1 Standalone C++ Engine Core**: Default since early 2025 (`v0.32+` line; `VLLM_USE_V1=1` only forces legacy V0), decoupling scheduling via POSIX `/dev/shm` lock-free SPSC ring buffers (`<= 0.15ms` step overhead, `>= 50%` MFU on H100 SXM5).
- **PagedAttention v3 & TMA**: Fixed $B=32$ token KV blocks (`<2.4%` internal fragmentation), FP8 KV cache (`fp8` / `fp8_e4m3`, halving `163.8 -> 81.9 KB/tok` on 70B), Hopper asynchronous TMA transfers, and `--gpu-memory-utilization` strictly capped at `0.88–0.90`.
- **Dynamic Chunked Prefill**: Adaptive chunks ($C_{chunk} \in [512, 2048]$, `--enable-chunked-prefill=true --max-num-batched-tokens 2048`), keeping kernel steps `<= 25ms`, TPOT tail jitter `<= +-1.8ms`, and P99 TTFT `<= 100ms`. Monolithic prompt prefill without chunking is strictly prohibited.
- **Radix Tree Prefix Caching & KV Offloading**: Memory-resident Radix Tree (`--enable-prefix-caching=true`, `>= 70%` warm hit rate, 88% HBM LRU watermark) plus 4-tier KV offloading (HBM3e -> DDR5 -> NVMe -> 400Gbps RoCEv2 RDMA `<= 3.5ms`).
- **Hardware Slicing (MIG & DRA GA v1.34+)**: NVIDIA MIG (`3g.40gb`) fault domains (unpartitioned software time-slicing prohibited) and Kubernetes Dynamic Resource Allocation (`resource.k8s.io/v1` `ResourceClaim` / `ResourceClaimTemplate`, GA v1.34+, CEL selectors, 12% VRAM headroom).

## 2. Pillar 5–8: SLM Distillation, FastMCP, FinOps/KEDA & Context Engineering
- **SLM Distillation & Hybrid Routing**: Synthetic `<think>` reasoning distillation from frontier teachers (original 2025 teacher DeepSeek-R1; current DeepSeek-V4, Qwen3.8-Thinking, GLM-5, gpt-oss) into 1.5B–7B QLoRA students (`>= 98.5%` FP16 accuracy after AWQ/GGUF quantization, `>= 90%` reasoning consistency) with complexity router ($\tau = 0.85$) cutting spend by `>= 65%`.
- **FastMCP Stream Transport**: FastMCP 2.x JSON-RPC 2.0 over Streamable HTTP (MCP spec `2025-03-26`; HTTP+SSE deprecated) or stdio, progressive streaming, Shadow DOM + CSP nonces, server-side ABAC/RBAC, and idempotency keys.
- **LiteLLM FinOps & KEDA Autoscaling**: 100% centralized gateway routing (no direct provider calls), mandatory headers (`x-team-id`, `x-service-name`, `x-budget-tier`), `<= 10%` daily tenant budget session circuit breaker, KEDA fronting `autoscaling/v2` HPA (`KEDA-NOT-HPA` on `vllm:num_requests_waiting=5` & `vllm:gpu_cache_usage_factor=0.80`), and `>= 16GiB` (64GiB large) `/dev/shm` tmpfs.
- **Context Engineering & Agent Memory (2026)**: Mitigate context rot via Compaction over window overflow, Just-in-Time Retrieval over pre-loading, Durable Notes over transcript replay, Sub-Agent Context Isolation, and Tool-Result Hygiene.

## 3. Continuous Evaluation & OWASP ASI01–ASI10 Security
- **Benchmarks & CI Evals**: Calibrate on τ²-bench (`pass^k` reliability), Terminal-Bench 2.0, BrowseComp, and harder enterprise suites (DeepEval, Ragas, promptfoo) with golden datasets and drift monitoring.
- **Defense-in-Depth**: Guardrails against prompt injection, jailbreaking, model extraction, and insecure outputs per OWASP ASI01–ASI10 + LLM Top 10, backed by Cilium Tetragon (`Sigkill` on `sys_execve`) and input/output sanitization.
