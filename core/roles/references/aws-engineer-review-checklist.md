## AWS Engineer Review Checklist

This reference checklist provides comprehensive cloud architecture, infrastructure-as-code, identity governance, compute optimization, and security verification criteria for AWS engineering to meet 2026–2027 SOTA standards. It establishes non-negotiable verification gates across OpenTofu KMS client-side state encryption, Crossplane Go compositions, Bottlerocket distroless container hosts, AWS IAM Zero-Trust with EKS Pod Identity, Karpenter declarative autoscaling, Graviton5/Trainium3/Inferentia2 compute acceleration, sidecarless VPC Lattice service networking, Bedrock PrivateLink isolation with Guardrails v2, and FinOps cost governance.

### 1. OpenTofu v1.13+ Client-Side State Encryption & IaC Architecture (`OPENTOFU-KMS-LOCK`)
- **In-Memory Client-Side State Encryption**:
  - all Infrastructure as Code (IaC) state files (`.tfstate`) and execution plan files must be encrypted client-side in-memory using OpenTofu v1.13+ before transmitting bytes to remote S3 or HTTP backends
  - configuration mandates an `encryption {}` block specifying `key_provider "aws_kms"` with authenticated AES-GCM (256-bit) and `enforced = true` on both `state` and `plan` blocks:
    ```hcl
    terraform {
      encryption {
        key_provider "aws_kms" "primary" {
          kms_key_id = "arn:aws:kms:us-east-1:123456789012:key/state-key-uuid"
          region     = "us-east-1"
          key_spec   = "AES_256"
        }
        method "aes_gcm" "state_encryption" {
          keys = key_provider.aws_kms.primary
        }
        state {
          method   = method.aes_gcm.state_encryption
          enforced = true
        }
        plan {
          method   = method.aes_gcm.state_encryption
          enforced = true
        }
      }
    }
    ```
  - relying solely on server-side S3 bucket encryption (SSE-S3 / SSE-KMS) without client-side encryption is strictly prohibited; unencrypted state uploads must be rejected fail-closed
- **Backend Resiliency & Native S3 State Locking**:
  - remote S3 state backend configured with **native S3 conditional-write locking (`use_lockfile = true`)** as the default (available since OpenTofu 1.10; current `v1.13.11`), object versioning enabled, IAM permission `s3:DeleteObject` scoped to `.tflock` lock objects, and bucket policies denying unencrypted transport (`aws:SecureTransport: false`); reserve `dynamodb_table` only for legacy/non-conditional-write S3-compatible stores
  - static analysis (TFLint, Trivy) and automated assertions (`tofu test`) executed in CI/CD before any plan promotion

### 2. Universal Cloud Control Planes & Crossplane v2.4+ Go Compositions (`CROSSPLANE-COMPOSITION-LOCK`)
- **Kubernetes-Native Cloud Resource Management**:
  - cloud infrastructure managed as Kubernetes custom resources via Composite Resource Definitions (XRDs) targeting Crossplane `v2.4+` (current minor `v2.5.0`, Nov 2026); platform teams expose high-level namespaced Composite Resources while shielding developers from raw cloud parameter complexity
  - Crossplane Compositions authoring in pipeline mode powered by compiled Go functions (`function-go-templating`) or KCL (`function-kcl`), replacing legacy unstructured YAML patch-and-transform with compile-time type validation, conditionals, and deterministic loops
  - continuous reconciliation loops actively detect and correct out-of-band AWS resource drift against desired XRD state
  - product development teams consume namespaced Composite Resources (`AppEnvironment`, `PostgreSQLInstance`) without requiring direct AWS IAM credentials or provider access — the separate Claim type is deprecated in Crossplane 2.x

### 3. Bottlerocket Distroless Node OS & EKS Host Security (`BOTTLEROCKET-LOCK`)
- **Distroless Container-Optimized Host OS**:
  - all managed EKS worker node pools and Karpenter node classes must enforce AWS Bottlerocket distroless container OS (`amiFamily: Bottlerocket` in `EC2NodeClass`); **RHEL for Amazon EKS** (re:Invent 2026) is the sole documented enterprise exception when strict hybrid on-prem OS parity is required
  - SELinux configured and actively operating in `enforcing` mode across all worker node pools
  - Linux kernel `dm-verity` cryptographic verification of root filesystem enabled at boot time; kernel halts immediately if root partition integrity check fails
  - root filesystem mounted strictly read-only; interactive shells (`/bin/sh`, `/bin/bash`) and package managers (`apt`, `yum`) completely eliminated from host filesystem
  - OS updates applied transactionally via `apiclient` over Unix domain socket (`/run/api.sock`) with automatic A/B rollback on boot failure

### 4. AWS IAM Zero-Trust, Identity Center & Access Governance (`AWS-IAM-ZERO-TRUST-LOCK`)
- **Zero Static Credentials & Centralized SSO**:
  - organization-wide Service Control Policy (SCP) enforces `iam:CreateAccessKey` deny at the root OU; zero static IAM users with long-lived `AKIA*` access keys in production accounts
  - AWS IAM Identity Center (SSO) integrated with enterprise IdP (Okta, Microsoft Entra ID) via SAML 2.0 and SCIM for all human operator access
  - short-lived STS session credentials (1h–4h TTL) enforced for all human engineers and administrative automation
- **Least-Privilege Policy Governance**:
  - customer-managed IAM policies specify exact actions and concrete resource ARNs; wildcard (`Resource: "*"`, `Action: "*"`) permissions are strictly prohibited in production
  - IAM Access Analyzer validation executed with zero public or cross-account access findings before any policy apply

### 5. AWS EKS Pod Identity (v1.31+) & Workload Credential Federation
- **Link-Local Credential Federation**:
  - all Kubernetes workload ServiceAccounts mapped via `aws eks create-pod-identity-association` (`PodIdentityAssociation`)
  - IAM trust policies scope service principal `pods.eks.amazonaws.com` with `sts:AssumeRole` and `sts:TagSession`; legacy OIDC provider trust policies (IRSA) eliminated
  - credentials delivered via link-local endpoint `169.254.170.23` (`AWS_CONTAINER_CREDENTIALS_FULL_URI`) by `eks-pod-identity-agent` daemonset, completely eliminating STS regional rate-limiting bottlenecks under rapid scaling spikes
- **Attribute-Based Access Control (ABAC)**:
  - STS session tags (`eks-cluster-name`, `kubernetes-namespace`, `kubernetes-service-account`) automatically propagated to downstream AWS API requests for fine-grained policy enforcement

### 6. Karpenter v1.x & EKS Auto Mode Declarative Autoscaling
- **Just-In-Time Node Provisioning, CNI Compatibility & Disruption Budgets**:
  - compute autoscaling declared via EKS Auto Mode (AWS-managed Karpenter; the default for new clusters, running managed **Amazon VPC CNI** and native Gateway API ALB routing) or self-managed Karpenter v1.x `NodePool` (`karpenter.sh/v1`) and `EC2NodeClass` (`karpenter.k8s.aws/v1`) manifests — retained when custom AMIs, **Cilium ENI eBPF CNI**, or node-level control require it:
    ```yaml
    apiVersion: karpenter.sh/v1
    kind: NodePool
    metadata:
      name: general-compute
    spec:
      template:
        spec:
          nodeClassRef:
            group: karpenter.k8s.aws
            kind: EC2NodeClass
            name: bottlerocket-arm64
          requirements:
          - key: "karpenter.k8s.aws/instance-family"
            operator: In
            values: ["c9g", "m9g", "r9g"]
          - key: "kubernetes.io/arch"
            operator: In
            values: ["arm64"]
      disruption:
        consolidationPolicy: WhenEmptyOrUnderutilized
        consolidateAfter: 1m
        budgets:
        - nodes: "10%"
    ```
  - static EC2 Managed Node Groups eliminated for dynamic microservice workloads

### 7. Graviton5, Trainium3 & Inferentia2 Compute Acceleration
- **Graviton5-First Compute Standard**:
  - general-purpose compute, microservices, and database workloads default to AWS Graviton5 (c9g, m9g, r9g — all GA by 2026-08; ~25% faster than Graviton4) ARM64 architecture; Graviton4 is permitted only where a Graviton5 family lacks regional availability
  - CI/CD build pipelines enforce multi-architecture container images (`linux/arm64,linux/amd64`)
- **Specialized AI/ML Silicon Acceleration**:
  - distributed generative AI training workloads deployed on Trainium3 (trn3) UltraServers (GA 2025-12; up to 4.4x Trn2 throughput, 144 chips, 20.7 TB HBM3e) via UltraClusters backed by Elastic Fabric Adapter (EFA v2) networking
  - high-throughput, low-latency LLM inference workloads benchmarked and deployed on Trainium3 or Inferentia2 (inf2) instances using AWS Neuron SDK

### 8. Sidecarless Service Networking with AWS VPC Lattice (Gateway API)
- **Sidecarless L7 Application Networking**:
  - cross-VPC and cross-account microservice communication declared via Kubernetes Gateway API (`GatewayClass: amazon-vpc-lattice`)
  - application routes declared via `HTTPRoute` manifests supporting weighted canary traffic splitting (e.g. 90/10) and path-based routing
  - zero Envoy proxy sidecars injected into pods for cross-service networking, eliminating 60–80% CPU and memory tax and removing proxy injection lifecycles
- **Network-Level IAM Authentication**:
  - Service Network Auth Policies enforce AWS IAM SigV4 mutual authentication at the network layer, denying unauthenticated requests with HTTP 403 Forbidden before reaching backend pods

### 9. Enterprise Multi-Account Architecture, Control Tower & SCP Guardrails
- **Landing Zone Governance & Account Factory for Terraform (AFT)**:
  - multi-account architecture deployed via AWS Control Tower with Account Factory for Terraform (AFT)
  - strict Organizational Unit (OU) hierarchy enforced: Core/Security, Infrastructure, Workloads (Production, Staging, Dev), and Sandbox
- **Non-Negotiable Service Control Policies (SCPs)**:
  - SCPs enforce root account API deny, CloudTrail and AWS Config immutability, mandatory cost allocation tags, and regional operation restrictions (`aws:RequestedRegion`)

### 10. Cloud Storage, Database Resiliency & KMS Encryption at Rest
- **Storage Protection, S3 Express One Zone, S3 Tables & S3 Files**:
  - Amazon S3 buckets enforce default server-side encryption with Customer-Managed Keys (SSE-KMS), S3 Block Public Access enabled at account and bucket levels, object versioning, and **S3 Intelligent-Tiering** as the default storage class path
  - deploy S3 Express One Zone for low-latency (<10ms) AI training checkpoints, **S3 Tables Direct Writes (`PutRows`)** for streaming Iceberg ingestion (up to 100,000 tables per bucket), and **S3 Files** for zero-VPC-boilerplate mounts on Bedrock AgentCore Runtime and Lambda MicroVMs
- **Database High Availability & KMS Key Rotation**:
  - Amazon RDS / Aurora deployed in Multi-AZ configuration with automated daily backups, deletion protection, and Performance Insights enabled
  - Amazon Aurora DSQL (GA since 2025-05; serverless distributed SQL, PostgreSQL-compatible, 99.999% multi-Region availability) evaluated before self-sharded designs for new distributed-SQL requirements
  - Customer-Managed KMS keys (CMK) configured with annual automated key rotation for all persistent EBS volumes, RDS clusters, and Secrets Manager stores

### 11. Amazon Bedrock & AI/ML Managed Infrastructure Isolation
- **PrivateLink VPC Isolation & Model ARN Scoping**:
  - Amazon Bedrock APIs accessed exclusively via PrivateLink VPC endpoints (`com.amazonaws.<region>.bedrock-runtime`); direct public routing is prohibited
  - Bedrock IAM policies specify exact model ARNs — including current-generation Amazon Nova 2 family ARNs (re:Invent 2025 release); wildcard model access (`bedrock:InvokeModel` on `*`) is strictly prohibited
- **Bedrock AgentCore Runtime (GA since 2025-10)**:
  - production agents run on AgentCore (up to 8-hour long-running task runtime, AgentCore Gateway policy engine, Memory with self-managed strategy) behind the same PrivateLink isolation and model ARN scoping as model invocation
- **Guardrails v2 & Token-Level Cost Tracking**:
  - production Bedrock endpoints enforce Guardrails v2 with contextual grounding threshold $\ge 0.7$, PII redaction filters, and denied topics
  - token-level cost attribution tags (`team-id`, `service-name`, `budget-tier`) attached to invocation metadata for granular billing attribution

### 12. AWS FinOps Engineering & Cost Attribution Governance
- **Mathematical Compute Efficiency & Unit Costing**:
  - cluster bin-packing and instance efficiency modeled continuously:
    $$\text{Efficiency}_{\text{node}} = \frac{\sum \text{Requested CPU} + \text{Requested Memory}}{\text{Total Allocatable Capacity}} \ge 0.85$$
  - total compute spend bounded across all running instance allocations:
    $$Cost_{\text{compute}} = \sum_{i=1}^N \left( R_{\text{instance}, i} \times (1 - D_{\text{savings}, i}) \times T_{\text{hours}, i} \right)$$
- **Shift-Left Tagging Enforcement**:
  - mandatory cost allocation tags (`team`, `service`, `environment`, `cost-center`) enforced via SCP at creation time; untagged resource provisioning blocked fail-closed
- **Database Savings Plans**:
  - steady-state database spend evaluated against Database Savings Plans (up to 35% savings across Aurora, RDS, DynamoDB, DocumentDB, Neptune, and ElastiCache) alongside Compute Savings Plans

### 13. Cloud-Native Observability, Telemetry & AWS Config Compliance
- **ADOT & Embedded Metric Format (EMF)**:
  - AWS Distro for OpenTelemetry (ADOT) Collector DaemonSet deployed with X-Ray trace propagation and W3C traceparent headers
  - CloudWatch Embedded Metric Format (EMF) utilized for high-cardinality metric generation directly from structured logs without custom metric API latency
- **Alarms & Automated Compliance**:
  - CloudWatch composite alarms configured with SNS routing to on-call paging systems; alarms evaluate percentiles (P99 latency), not averages
  - AWS Config conformance packs (CIS AWS Foundations Benchmark) active with automated EventBridge remediation rules

### 14. Machine Contract Artifacts & DevOps Handoff (`aws-infra-spec.json`)
- **Structured JSON Delivery Artifact**:
  - handoff artifact emitted and validated against `contracts/schemas/aws-infra-spec.json`
  - mandatory properties populated: `spec_id`, `system_name`, `aws_account`, `region`, `resource_map`, `iam_roles`, `cost_attribution`
  - authoritative delivery completed to DevOps Engineer for `deployment-plan.json` generation and Kubernetes manifest binding

### 15. Gate Review & Contract Conformance Verification Table
| Verification Gate | Target Invariant | Required Tool / Command | Pass Criteria |
| :--- | :--- | :--- | :--- |
| **OpenTofu KMS Encryption** | AES-GCM 256 client state | `tofu state pull \| file -` | State payload encrypted binary |
| **Pod Identity Mapping** | Zero IRSA trust policies | `aws eks list-pod-identity-associations` | Association active; STS link-local |
| **Bottlerocket Integrity** | dm-verity enabled | `kubectl get ec2nodeclass -o yaml` | `amiFamily: Bottlerocket` |
| **Karpenter Disruption** | Node budget $\le 10\%$ | `kubectl get nodepool -o yaml` | `budgets: [{nodes: "10%"}]` |
| **Zero Wildcard IAM** | Zero `Action: "*"` | `aws access-analyzer validate-policy` | 0 security errors/warnings |
| **Graviton5 Standard** | Architecture == arm64 | `kubectl get nodes -L kubernetes.io/arch` | 100% arm64 for microservices |
| **Handoff Contract** | Valid `aws-infra-spec.json` | `python3 core/scripts/validate-contracts.py` | 100% schema compliant |

### 16. 2026-10 Modernization Gates
- **Silicon-Currency Gate**: compute baselines default to current-generation GA silicon — Graviton5 (c9g/m9g/r9g, all GA by 2026-08) and Trainium3 (trn3, GA 2025-12); Graviton4/Trainium2 defaults require a documented regional or compatibility exception.
- **Crossplane-2.x Gate**: control-plane compositions target Crossplane v2.4+ with namespaced Composite Resources; the separate Claim type is deprecated — new v1.x-style Claim workflows fail currency review.
- **OpenTofu-1.13 Gate**: IaC toolchains run OpenTofu v1.13+ (client-side KMS encryption unchanged); pre-1.12 toolchains fail currency review (1.12 support ends 2027-02).
- **Auto-Mode-Aware Autoscaling Gate**: new clusters default to EKS Auto Mode (managed Karpenter); self-managed Karpenter v1.x requires a documented custom-AMI or node-control rationale.
- **Bedrock-AgentCore Gate**: production agent deployments run on AgentCore (GA 2025-10) behind PrivateLink isolation; self-managed agent runtimes need an explicit exception.
- **Aurora-DSQL Gate**: new distributed-SQL requirements evaluate Aurora DSQL (GA 2025-05) before self-sharded RDS/Aurora designs; Database Savings Plans are part of every steady-state cost review.

### 17. 2026-12 re:Invent & Architecture Reconciliation Gates
- **Auto-Mode-vs-Cilium Reconciliation Gate**: new EKS Auto Mode clusters retain managed Amazon VPC CNI (eBPF network policies + native Gateway API ALB); Cilium ENI IPAM + kube-proxy replacement (`CILIUM-EBPF-ENI-LOCK`) is enforced strictly on self-managed EKS EC2/Karpenter nodes and EKS Hybrid Nodes; VPC Lattice handles cross-VPC east-west mesh orthogonally.
- **Native S3 Lockfile Gate (`use_lockfile = true`)**: OpenTofu S3 backends (`v1.13.11`) default to native conditional-write state locking (`use_lockfile = true`) with S3 Versioning instead of extra DynamoDB lock tables unless legacy S3-compatible storage lacks conditional writes.
- **Bedrock Gateway & S3 Files Gate**: production Bedrock AI workloads adopt Bedrock Gateway & Smart Routing dollar spend caps (when available), Bedrock AgentCore / Claude Managed Agents behind PrivateLink, and S3 Files mounts without manual VPC boilerplate.
- **S3 Tables `PutRows` & Intelligent-Tiering Gate**: streaming Iceberg workloads evaluate S3 Tables Direct Writes (`PutRows`) and default S3 Intelligent-Tiering for automated cost-class tiering.
- **Silicon Expansion Gate**: Graviton5 Nitro v7 instances, Trainium3SR (SRAM inference), and RHEL for Amazon EKS (hybrid exception only) are governed under current quarterly silicon & OS currency.
