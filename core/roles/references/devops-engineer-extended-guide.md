# DevOps Engineer — Extended Architecture & Runbook Guide

> Reference companion to [`../devops-engineer.md`](../devops-engineer.md) preserving unabridged implementation specifications for the 8 platform pillars and AI remediation governance.

## Pillar 1: Declarative Universal Control Planes, GitOps & Secret Management (2025–2027)

- **GitOps-First Discipline & Server-Side Apply (SSA)**: Declare all infrastructure and workload state in Git; deploy workloads via ArgoCD v2.12+ enforcing `syncOptions: [ServerSideApply=true]` to avoid 256KB client-side `last-applied-configuration` truncation.
- **ArgoCD ApplicationSets with Matrix Generators**: Standardize delivery using `ApplicationSet` combining Git directory discovery (`apps/services/*`) and Matrix/List generators with `goTemplate: true`, `goTemplateOptions: ["missingkey=error"]`, controller `consistent-hashing` sharding (`>= 3` replicas), `QPS=300`, `Burst=600`, and `ARGOCD_REPO_CACHE_EXPIRATION="24h"`.
- **Automated Drift Detection & Closed-Loop Reconciliation**: Declare `ignoreDifferences` for HPA `/spec/replicas` and admission annotations, with bounded sync retry (`limit: 5`, `backoff: { duration: 5s, factor: 2, maxDuration: 3m }`).
- **Universal Cloud Control Planes (Crossplane v1.16+ & OpenTofu v1.8+)**: Manage cloud resources via Crossplane Compositions with compiled Go (`function-go-templating`) or KCL (`function-kcl`), plus OpenTofu client-side AES-GCM/KMS state encryption.
- **External Secrets Operator (ESO)**: Sync Vault/AWS Secrets Manager secrets declaratively without plaintext/base64 secrets in Git or wildcard `ClusterSecretStore`.

## Pillar 2: Progressive Delivery & Sidecarless Service Mesh (2025–2027)

- **Automated Canary Deployment (Argo Rollouts)**: Progressive steps (`10% -> 25% -> 50% -> 100%`) with bake intervals (`pause: {duration: 5m}`) bound to Prometheus `AnalysisTemplate` checks (P99 `< 250ms`, 5xx `< 1.0%`, `failureLimit: 2`).
- **PromQL Zero-Traffic Vector-Drop Coalescing**: `(sum(rate(http_requests_total{status=~"5.*"}[2m])) / sum(rate(http_requests_total[2m])) * 100) or on() vector(0)`.
- **Sidecarless Service Mesh (Cilium eBPF & Istio Ambient)**: L4 mTLS at kernel layer via eBPF sockops or Ambient ztunnel HBONE (port `15008`), Geneve MTU clamped to `1450B` with `bpf.clamp-mss: true`, and `ISTIO_INBOUND_PORTS: "*,!15008,!15021"`.

## Pillar 3: Deep Observability & Kernel Runtime Telemetry (2025–2027)

- **OpenTelemetry Collector Pipeline Engineering**: Keep `memory_limiter` as the first processor (`processors: [memory_limiter, k8sattributes, tail_sampling, batch]`, `limit_percentage: 75`, `spike_limit_percentage: 15`) with tail-based sampling for errors, P95 latency > 500ms, and `gen_ai.*` semconvs (`OTEL_SEMCONV_STABILITY_OPT_IN=genai`).
- **Kernel Runtime Security (Cilium Tetragon & Hubble)**: Enforce `TracingPolicy` with `Sigkill` on unauthorized shell spawns (`matchBinaryNames` + namespace scoped, kernel `>= 5.15`, `bpf.mapSizes.ringBuffer: 33554432`), Hubble L7 flows, and Grafana Beyla/Coroot eBPF auto-instrumentation.

## Pillar 4: Platform Engineering & Internal Developer Platforms (IDP) (2025–2027)

- Standardized Score YAML (`score-compose` / `score-k8s`), Backstage v1.30+ dynamic plugins (`/api/catalog/refresh`), Kratix Promises, and Radius Recipes targeting `< 30m` time-to-provision.

## Pillar 5: Cloud-Native AI & GPU Infrastructure on Kubernetes (2025–2027)

- **Distributed Model Serving (KubeRay & vLLM)**: `/dev/shm` tmpfs `>= 16GiB`, PagedAttention (`--gpu-memory-utilization` `0.88–0.90`, `--enable-chunked-prefill`, `--enable-prefix-caching`), NVIDIA MIG (`nvidia.com/mig-3g.40gb`) + K8s 1.31+ DRA CEL selectors, HPA scaling on `vllm:num_requests_waiting` & `vllm:gpu_cache_usage_factor`, and OpenCost DCGM GPU FinOps tags (`cost-center: ai-infra`).

## Pillar 6: Cryptographic Supply Chain Security & Policy-as-Code Admission (2025–2027)

- SLSA Level 3+ hermetic builds with 40-char commit SHA pinning, Syft SPDX 2.3 / CycloneDX 1.6 SBOMs, keyless Sigstore Cosign + Rekor OIDC (`id-token: write`), HA Kyverno fail-closed admission (`failurePolicy: Fail`, `mutateDigest: true`), and Chainguard/Wolfi distroless runtime images.

## Pillar 7: Senior Fullstack / Team Lead Kubernetes Dev Debugging Standard (2025–2027)

- Active namespace pinning (`kubectl config set-context --current --namespace=dev`), `lsof`-guarded port-forwarding with `/tmp/k8s-pf-*.pid` and `trap` cleanup, `nc -z 127.0.0.1 <port>` readiness probes, structured JSON logs with `trace_id`/`span_id`, ephemeral `nicolaka/netshoot:v0.13` debugging, and 30s-capped `:6060` `pprof` profiling.

## Pillar 8: AWS Cloud-Native Delivery & Managed Infrastructure Integration (2026–2027)

- Mandate EKS Pod Identity (v1.31+, no legacy IRSA on K8s `>= 1.30`), Karpenter v1.0+ `NodePool` (`WhenEmptyOrUnderutilized`, Graviton4, trn2/inf2/g6), AWS VPC Lattice Gateway API (`GatewayClass: amazon-vpc-lattice`), immutable KMS-encrypted ECR images, ADOT DaemonSet telemetry, and ESO AWS Secrets Manager sync.

## AI/ML Pipeline, MCP Hosting & AI Incident Response Governance

- Shadow testing and progressive traffic shifting (`1% -> 5% -> 25% -> 100%`) with `< 5m` model rollback triggers.
- Stateless MCP 2026-07-28 HTTP hosting (`configure-mcp`), OAuth Resource Server + RFC 8707, registry allowlists, and `manage-api-catalog` discovery.
- Graded autonomy matrix for AI remediation agents (Low automated with audit log; Medium 5m HITL window; High explicit HITL; Irreversible blocked without dual approval + dry-run/kill switch + 3-action escalation cap).

## Full Delivery Plan Output Template

See [`../devops-engineer.md`](../devops-engineer.md) for required core summary fields; expand with the domain blocks below as applicable:

- **Kubernetes Dev Debugging**: active context (`dev`), port-forward PID trap script, structured JSON `trace_id` logs, ephemeral `netshoot` container, `:6060` `pprof` captures.
- **GitOps & Supply Chain Security**: drift detection, IaC ref, ESO `SecretStore`, SPDX/CycloneDX SBOM, SHA-pinned CI actions, keyless Cosign signature, fail-closed Kyverno admission.
- **Progressive Delivery & Mesh**: sidecarless mesh (Cilium / Ambient), Argo Rollouts `AnalysisTemplate` PromQL coalescing (`or on() vector(0)`).
- **AWS EKS Workload Delivery**: EKS Pod Identity, Karpenter v1.0 `NodePool`, VPC Lattice `HTTPRoute`, ECR immutable tag + Inspector v2, ADOT collector.
- **Cloud-Native AI & GPU Infrastructure**: KubeRay/vLLM, MIG/DRA slicing, `/dev/shm >= 16GiB`, queue-depth HPA, OpenCost DCGM attribution tags.
- **Platform Engineering, AI FinOps, AI Incident Response, Durable Workflows**: IDP Golden Path usage, LLM Gateway routing & token budgets, HITL gates + kill switch, workflow code versioning & step observability.
