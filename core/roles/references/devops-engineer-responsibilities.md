# DevOps Engineer — Detailed Governance & Failure Runbooks

Reference supplement for [`devops-engineer.md`](../devops-engineer.md) covering detailed AI FinOps enforcement, durable workflow deployment, and production failure-mode mitigations. See also [`devops-engineer-extended-guide.md`](devops-engineer-extended-guide.md) and [`devops-engineer-review-checklist.md`](devops-engineer-review-checklist.md).

## 1. AI FinOps Enforcement

- **LLM Gateway as mandatory cost-control choke point**:
  - Route 100% of internal LLM calls through a centralized LLM Gateway/Proxy (LiteLLM, PortKey, or equivalent); direct provider API calls from application code are a policy violation.
  - Enforce per-team token budgets (hard `429` when exceeded), mandatory attribution tags (`team-id`, `service-name`, `budget-tier`), request/response cost audit logs, provider failover, and rate limiting.
  - Block CI/CD deploys for services missing attribution headers ("Shift-Left FinOps").
- **GPU cost attribution (self-hosted inference)**:
  - Use Kubecost or OpenCost with DCGM Prometheus relabeling to map GPU utilization to team namespaces.
  - Enforce per-namespace GPU quotas with pre-overrun alerts; reject unlabeled GPU manifests (`cost-center`, `team`) at admission control.
- **Value-Per-Token unit economics**:
  - Track business output per inference dollar (revenue, task completion rate, or utility score per 1K tokens) and publish monthly team scorecards.

## 2. Durable Workflow Deployment

- **Cloudflare Workflows**:
  - Deploy Workflow scripts via `wrangler deploy` with workflow bindings in a dedicated CI job step separate from standard Workers.
  - Preserve backward compatibility for in-flight executions (old and new versions co-exist); gate new workflow adoption with feature flags and emit structured per-step logs (execution ID, step name, non-PII input summary, duration, status).
- **Temporal Workers**:
  - Version workflow code independently via `workflow.GetVersion()` (Go) or `workflow.patched()` (Python/TypeScript); verify active executions via `tctl wf list` before removing old branches.
  - Separate task-queue pollers for long-running LLM activities vs fast local activities; sequence CI/CD as: (1) worker image build/push, (2) search-attribute schema migration, (3) rolling Kubernetes worker update.

## 3. Detailed Production Failure Modes & Mitigations

1. **GitOps Reconciliation Storms (5,000 Apps)**: Concurrent multi-cluster syncs saturate `application-controller` workqueues and trigger K8s APF drops. Mitigate with consistent-hashing sharding (`>= 3` replicas), `QPS=300` / `Burst=600`, tmpfs-backed `argocd-repo-server` (`ARGOCD_REPO_CACHE_EXPIRATION="24h"`), Redis HA gzip, and `ApplicationSet` progressive sync waves with `ignoreDifferences`.
2. **Service Mesh eBPF Kernel Routing Loops & Path MTU Drops**: 50B Geneve encapsulation drops `>1,450B` DF packets; ambient ztunnel loops on port `15008`. Mitigate with `bpf.clamp-mss: true`, `1,450B` Geneve MTU, `>= 524,288` BPF conntrack entries, and `ISTIO_INBOUND_PORTS: "*,!15008,!15021"`.
3. **Tail-Based Sampling OOM in OTel Collector**: Placing `memory_limiter` after `tail_sampling` causes `OOMKilled` (exit `137`). Declare `memory_limiter` FIRST (`limit_percentage: 75`, `spike_limit_percentage: 15`), cap `decision_wait` at `5s–10s`, and hash on `trace_id` via `loadbalancingexporter`.
4. **Tetragon Sensor Overload & BPF Verifier Rejection**: Unscoped kprobes on `sys_enter_read`/`sys_enter_write` saturate ring buffers or fail 4,096-insn verifier limits on older 5.4 kernels. Filter by `matchBinaryNames` and namespace, require kernel `>= 5.15 LTS` with BTF, allocate `>= 32MB` ring buffer (`33554432`), and pre-verify with `tetra tracingpolicy generate`.
5. **Silent GPU Underutilization & KV-Cache Fragmentation**: Scaling on `DCGM_FI_DEV_GPU_UTIL` misses queue saturation, while `--gpu-memory-utilization 0.95` triggers CUDA OOM. Cap at `0.88–0.90`, enable chunked prefill + prefix caching, scale HPA on `vllm_num_requests_waiting_per_pod` (target `5`), isolate via MIG `3g.40gb` or DRA, and mount `16GiB+` `/dev/shm`.
6. **Kyverno Webhook Fail-Open Exploit**: `failurePolicy: Ignore` allows unsigned images during controller restarts. Enforce `failurePolicy: Fail`, `validationFailureAction: Enforce`, `mutateDigest: true`, `>= 3` HA replicas, `PodDisruptionBudget` (`minAvailable: 2`), and `priorityClassName: system-cluster-critical`.
