# DCGM Telemetry, Kubecost GPU Attribution & MIG FinOps Specifications

Normative reference for `setup-gpu-finops`: hardware telemetry standardization, fractional GPU allocation math, speculative decoding cost modeling, and idle scale-to-zero rules.

## 1. Fractional Cost Attribution Model

- **NVIDIA MIG Isolation**: Partition multi-tenant H100/A100/B200 GPUs (e.g., `3g.40gb`) so each pod receives dedicated memory bandwidth and SM slices with zero cross-tenant OOM blast radius.
- **Fractional Cost Formula**:
  $$\text{Cost}_{\text{pod}} = \text{Rate}_{\text{node\_hourly}} \times \frac{\text{Slice}_{\text{pod}}}{\text{Slices}_{\text{total}}} \times \Delta t_{\text{hours}}$$
- Normalize DCGM exporter metrics (`port 9400`) via OTel Collector into `hw.gpu.utilization`, `hw.gpu.memory.used`, and `hw.gpu.power.usage`, enriched with `k8s.namespace.name`, `team_id`, and `model_name`.

## 2. Idle Waste & Throughput-per-Dollar Gates

- Configure KEDA `ScaledObject` on `vllm:num_requests_waiting` with `cooldownPeriod: 900s` (prevents flapping) to scale idle GPU pools to `0`.
- Trigger low-utilization waste alert when `avg_over_time(DCGM_FI_DEV_GPU_UTIL[30m]) < 15` on allocated pods.
- Gate EAGLE-3/MTP speculative decoding strictly on empirical draft acceptance $\alpha \ge 0.70$; below `0.70`, disable drafting due to negative throughput-per-dollar ROI.
