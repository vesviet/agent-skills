# AWS Engineer — Detailed Infrastructure & Modernization Reference

Reference supplement for [`aws-engineer.md`](../aws-engineer.md) covering detailed IaC, compute, IAM, networking, storage, Bedrock AI, FinOps, and failure-mode runbooks. See also [`aws-engineer-review-checklist.md`](aws-engineer-review-checklist.md).

## 1. Infrastructure as Code & Universal Control Planes
- **OpenTofu v1.13+ with KMS State Encryption**: Declare client-side state encryption using AES-GCM (256-bit) backed by AWS KMS (`aws_kms`) with `enforced = true` on both state and plan blocks (`v1.13.11`); configure remote S3 backend with native S3 conditional-write locking (`use_lockfile = true`, S3 Versioning + `s3:DeleteObject` on `.tflock`), reserving `dynamodb_table` only for legacy backends, alongside bucket policies denying unencrypted transport.
- **Crossplane v2.4+ Go Compositions**: Declare cloud infrastructure via Composite Resource Definitions (XRDs) using pipeline mode with compiled Go (`function-go-templating`) or KCL (`function-kcl`) functions for compile-time validation and closed-loop drift reconciliation (`v2.4+` / `v2.5.0`); use namespaced Composite Resources (`Claim` type is deprecated).
- **Module Architecture**: Build versioned IaC root modules with explicit input validations, preconditions, postconditions, and `tofu test` assertion suites.

## 2. Hardened Compute, Zero-Trust IAM & Networking
- **Bottlerocket & EKS Auto Mode / Karpenter v1.x**: Enforce Bottlerocket distroless OS (`amiFamily: Bottlerocket`, SELinux `enforcing`, kernel `dm-verity`, read-only rootfs, zero host shells, transactional updates via `/run/api.sock`; RHEL for Amazon EKS only as a documented exception). Default new clusters to EKS Auto Mode (managed Amazon VPC CNI + native Gateway API ALB); use self-managed Karpenter v1.x `NodePool` (`WhenEmptyOrUnderutilized`, 1m `consolidateAfter`, `budgets: [{nodes: "10%"}]`) only when custom AMIs or Cilium ENI IPAM + kube-proxy replacement are required.
- **Silicon Rightsizing**: Default to AWS Graviton5 (`c9g, m9g, r9g`); train distributed LLMs on Trainium3 (`trn3`) UltraServers (GA 2025-12, up to 4.4x Trn2 throughput, 144 chips, 20.7 TB HBM3e) with EFA v2; evaluate Trainium3SR and Inferentia2 (`inf2`) with AWS Neuron SDK.
- **Zero-Trust IAM**: Root SCP denying `iam:CreateAccessKey` (no static `AKIA*` keys); IAM Identity Center SSO (Okta/Entra ID via SAML 2.0 + SCIM, 1h–4h STS TTL); EKS Pod Identity v1.31+ (`pods.eks.amazonaws.com`, local daemonset `169.254.170.23`); zero `Resource: "*"` in customer-managed policies; IAM Access Analyzer pre-apply checks; Control Tower SCPs.
- **VPC Lattice & PrivateLink**: Hub-and-spoke Transit Gateway with non-overlapping CIDRs and per-AZ NAT Gateways; sidecarless L7 mesh via Kubernetes Gateway API (`GatewayClass: amazon-vpc-lattice`) with IAM SigV4 mTLS; PrivateLink VPC endpoints for S3, DynamoDB, Bedrock, Secrets Manager, STS, and ECR.

## 3. Storage, Bedrock AI, FinOps & Observability
- **Storage & Databases**: Default SSE-KMS + S3 Block Public Access + versioning + S3 Intelligent-Tiering; S3 Express One Zone (`<10ms` checkpoints); S3 Tables Direct Writes (`PutRows`, Iceberg); S3 Files for Bedrock AgentCore & Lambda; RDS/Aurora Multi-AZ (deletion protection, Performance Insights, KMS); Amazon Aurora DSQL (GA 2025-05, 99.999% multi-Region); DynamoDB global tables (on-demand, PITR); ElastiCache Redis Multi-AZ + AUTH.
- **Amazon Bedrock**: PrivateLink-only (`bedrock`, `bedrock-runtime`); exact model ARNs (Amazon Nova 2, Amazon Ergo; never `*`); Guardrails v2 (`>= 0.7` grounding, PII redaction); Amazon Bedrock Gateway & Smart Routing for user/group/IAM spend caps; attribution tags (`team-id`, `service-name`, `budget-tier`); Bedrock AgentCore (GA 2025-10, up to 8h runtime, Gateway policy engine, S3 Files) & Claude Managed Agents.
- **Shift-Left FinOps & Observability**: Fail-closed SCP enforcing `team`, `service`, `environment`, `cost-center`; monthly Compute Optimizer reviews + Spot; Compute & Database Savings Plans (up to 35% DB savings); CloudWatch EMF + Container Insights; ADOT Collector DaemonSet (X-Ray + W3C `traceparent`); composite P99 alarms; AWS Config CIS + Security Hub.

## 4. Detailed Production Failure Modes
1. **Plaintext State Exposure in S3** (`OPENTOFU-KMS-LOCK`): Enforce OpenTofu v1.13+ client-side KMS encryption (`enforced = true`) + S3 TLS-only policy.
2. **Unreconciled Cloud Drift** (`CROSSPLANE-COMPOSITION-LOCK`): Crossplane v2.4+ Go compositions with closed-loop reconciliation.
3. **Host OS Compromise** (`BOTTLEROCKET-LOCK`): Bottlerocket `dm-verity` + SELinux `enforcing` + read-only rootfs.
4. **Credential Theft / STS Throttling** (`AWS-IAM-ZERO-TRUST-LOCK`): Root SCP denying `iam:CreateAccessKey`, IAM Identity Center, and EKS Pod Identity (`169.254.170.23`).
5. **Public Bedrock Exfiltration** (`BEDROCK-ISOLATION-LOCK`): PrivateLink endpoints + SCP denying public Bedrock API calls.
6. **Ungoverned Cost Overrun** (`FINOPS-LOCK`): Fail-closed SCP requiring `team`, `service`, `environment`, `cost-center` tags.
