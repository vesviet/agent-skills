# Service Release Readiness Audit Rubric

Normative reference for `review-service`: two-axis release readiness scoring (Code & Contracts + Operations & SLOs), cross-service blast radius checks, and rollback proof.

## 1. Seven-Dimension Release Gate

| Dimension | Blocking Release Criterion | Evidence Required |
| :--- | :--- | :--- |
| **1. Contracts** | Zero unversioned breaking changes on OpenAPI/Protobuf/AsyncAPI | Schema diff + consumer compatibility check |
| **2. Migrations** | `SET lock_timeout = '2s'`, concurrent indexes, safe deploy-before-code order | Migration dry-run + rollback note |
| **3. SLO & Error Budget** | No active MWMBR alerts; remaining monthly budget $> 10\%$ | Dashboard snapshot or PromQL output |
| **4. Supply Chain** | CycloneDX/SPDX SBOM attached; 0 new reachable Critical/High CVEs | Trivy/Grype + lockfile check |
| **5. Security & Auth** | Default-deny authz, redacted logs, secrets in vault/ExternalSecrets | `security-audit` summary |
| **6. Resilience** | Dependency failure tested (staging/chaos); timeouts & circuit breakers active | Staging drill or canary log |
| **7. Rollback** | Verified previous immutable image/revision + backward-compatible DB state | Explicit rollback command/steps |

## 2. Disposition Rules

- Emit **`Ready`** only when all 7 dimensions pass with observed evidence.
- Emit **`Needs Work`** when important/follow-up items remain with low blast radius.
- Emit **`Not Ready`** when any Blocking gate fails or validation was skipped on a critical path.
