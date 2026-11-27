# vLLM v1 PagedAttention & Multi-Tier KV Offloading Specifications

Normative reference for `deploy-vllm-inference`: vLLM V1 standalone C++ architecture, FP8 KV-cache budgeting, dynamic chunked prefill, and Kubernetes DRA / MIG scheduling.

## 1. VRAM & KV-Cache Sizing Formula

$$\text{VRAM}_{\text{total}} = \text{Weights}_{\text{FP8/FP16}} + \text{KV-Cache}_{\text{FP8}} + \text{Activation}_{\text{workspace}} + 0.12 \times \text{VRAM}_{\text{total}}$$

- Maintain `--gpu-memory-utilization` strictly inside `[0.88, 0.90]` (never `>= 0.95`).
- Set `--kv-cache-dtype fp8` and `--block-size 32` to hold internal KV fragmentation below `2.4%`.
- Mount `tmpfs` `/dev/shm` $\ge 16\text{GiB}$ (`64GiB` for `TP=8`) to prevent NCCL bus timeouts.

## 2. Prefill Chunking & Prefix Caching

- Enable `--enable-chunked-prefill=true` with `--max-num-batched-tokens 2048` so long-context prefills interleave with decode steps (locking TPOT jitter within $\pm 2.0\text{ ms}$).
- Verify `--enable-prefix-caching=true` (Radix Tree APC); isolate tenant deployments/MIG slices (`3g.40gb` or K8s GA `resource.k8s.io/v1` DRA) so cached KV prefixes never cross tenant trust boundaries.

## 3. Queue-Depth Autoscaling (KEDA + HPA)

- Trigger scale-out strictly on `vllm:num_requests_waiting` (target: `5` waiting requests/pod) and `vllm:gpu_cache_usage_factor > 0.80` — NEVER autoscale purely on `DCGM_FI_DEV_GPU_UTIL`.
