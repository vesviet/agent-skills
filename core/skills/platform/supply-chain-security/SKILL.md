---
name: supply-chain-security
description: Implement software supply chain security by generating SBOMs (CycloneDX/SPDX), enforcing SLSA build provenance levels, integrating artifact signing (Sigstore), and maintaining VEX context for vulnerability management. Use when hardening CI/CD pipelines, generating per-build inventory, achieving SLSA Level 2 or 3 compliance, or auditing third-party dependencies including MCP server registries.
version: 1.0.0
allowed-tools: ['read_file', 'write_file', 'edit_file', 'create_file', 'search_code', 'run_tests', 'run_linter', 'run_build', 'execute_command']
---

# Supply Chain Security

Use this skill when hardening the software supply chain against tampering, undisclosed vulnerabilities, and dependency risks. Applies to application builds, AI/ML pipeline artifacts, MCP server registries, and agent skill registries.

## When to Use

- hardening CI/CD pipelines and pinning build actions to 40-char SHAs
- generating CycloneDX 1.6 SBOMs (including AI/ML BOMs & CBOMs) and VEX documents
- achieving SLSA v1.2 Build L3 / Dependency Ingestion Provenance with Sigstore signing
- auditing third-party packages, agent skills, and MCP server registries

## Core Rules

- **SBOM-first & Living Inventory**: generate CycloneDX 1.6 / SPDX SBOMs at build time, store alongside artifacts, and stream continuously into SCA (`Dependency-Track` / `GUAC`) for blast-radius CVE queries
- **SLSA v1.1 / v1.2 Multi-Track Integrity**: target SLSA Build Level 3 for externally consumed workloads; pin all third-party CI actions strictly to 40-char commit SHAs (never floating `@v4` tags) and adopt SLSA v1.2 Build Environment & Dependency Ingestion Provenance (L2 minimum, L3 for public deps)
- **UNSIGNED-UNDEPLOYABLE Gate**: sign all container images, packages, and SBOMs with Sigstore / Cosign keyless OIDC provenance; treat unsigned agent-built or CI-built artifacts as undeployable
- **Evidence-Backed VEX Context**: emit CycloneDX 1.6 VEX (`not_affected` with `code_not_reachable` AST/call-graph proof via `govulncheck` / `osv-scanner`) rather than suppressing reachable CVEs
- **OWASP ASI04 & AST02 Pinning**: pin skills, packages, and MCP server registries (`server.json`) by immutable digest/hash with verified publisher identity; reject range/floating specs
- **CycloneDX 1.6 AI/ML BOMs**: record model weight SHA-256 digests, training corpus provenance, quantization metadata, and EU AI Act Article 13 transparency attributes
- **AI Code Provenance**: apply identical SLSA provenance and `npm audit` / `pip-audit` gates to AI-generated code and human code alike

## SLSA & SBOM Quick Reference

| Level / Format | Standard Target | Companion Artifact |
| :--- | :--- | :--- |
| **SLSA L2 / L3** | Signed tamper-resistant / hermetic build + SHA-pinned runners | [`examples/github-actions-sbom-cosign.yaml`](examples/github-actions-sbom-cosign.yaml) |
| **CycloneDX 1.6** | DevSecOps, VEX exploitability, AI/ML BOMs, PQC CBOMs | [`references/slsa-provenance-and-sbom-sigstore.md`](references/slsa-provenance-and-sbom-sigstore.md) |
| **SPDX 2.3** | Legal license review & regulatory conformance dossiers | `sbom.spdx.json` alongside artifact |

## Suggested Process

### 1. Generate Build-Time SBOM & Dependency Provenance
Emit CycloneDX 1.6 (`sbom.cdx.json`) per build with SHA-pinned generators and feed continuously into Dependency-Track / GUAC; include publisher identity & pinned hashes for MCP servers.

### 2. Enforce SLSA L3 Provenance & Cosign Keyless Signing
Run builds in ephemeral runners using SHA-pinned actions, attach in-toto SLSA provenance, and attest `cosign attest --type cyclonedx <image-digest>` via GitHub OIDC.

### 3. Triage CVEs via Reachability & VEX
Verify AST reachability cleanly before issuing VEX `not_affected` statements (`"specVersion": "1.6"`), blocking builds when reachable High/Critical CVEs lack verified patches.

### 4. Verify Before Deployment (`deployment-plan.json`)
Gate Kyverno / admission policies fail-closed on verified Cosign signatures, SLSA L3 attestations, and `contracts/schemas/deployment-plan.json` parity.

## Red Flags

| Rationalization Thought | Reality & Required Action |
| :--- | :--- |
| "Pin GitHub Actions with `@v4` — SHA hashes are annoying to read." | Mutable tags allow silent supply-chain hijack (SLSA L3 breach); pin every CI action strictly to its 40-char commit SHA. |
| "Mark transitive Critical CVEs as `not_affected` in VEX so the release pipeline turns green." | Unverified VEX rubber-stamping hides live exploit paths (`ASI09`); require AST call-graph unreachability evidence (`govulncheck`/`osv-scanner`). |
| "Ship the image without Cosign signature or SBOM now and attach them after deploy." | Violates `UNSIGNED-UNDEPLOYABLE` and build-time integrity; fail-closed admission blocks unsigned or unattested artifacts. |
| "Skip pinning and SBOM checks for internal MCP servers or AI-generated helper packages." | Unpinned MCP dependencies invite rug pulls (`MCP04` / `ASI04`); catalog every MCP & model artifact in CycloneDX 1.6. |

## Checklist

- [ ] CI actions pinned to 40-char commit SHAs (zero floating version tags)
- [ ] CycloneDX 1.6 SBOM (+ AI/ML BOM if models included) generated and stored alongside artifact
- [ ] SLSA Build Level 3 provenance attached and verified via Cosign / Sigstore keyless OIDC
- [ ] Evidence-backed VEX context (`code_not_reachable`) authored for non-exploitable CVEs only
- [ ] SBOM streamed continuously into Dependency-Track / GUAC SCA alerts
- [ ] MCP server dependencies and agent skills pinned by immutable hash with publisher proof
- [ ] Unsigned or provenance-missing artifacts blocked fail-closed prior to deploy

## Output Contracts

When this skill is invoked as part of a coordinated multi-role delivery, emit:
- **`contracts/schemas/deployment-plan.json`** — Required fields: `infrastructure_changes[]`, `config_updates[]`, and `validation_run`, attaching SBOM, SLSA provenance, and VEX paths (`produced_by_role` set cleanly). Skip for solo refactoring.

## Common Rationalizations

| Rationalization | Reality |
|---|---|
| "Deploy first, monitor later" | Liveness/readiness probes, resource limits, and rollback plans required pre-deploy. |
| "Observability is optional" | Structured logging, RED/USE metrics, and distributed tracing mandatory. |
| "CI/CD can be manual" | Automated pipeline with sandbox tiers (Tier 1-3) per execution-sandbox.md. |
| "Secrets in config maps are fine" | ExternalSecrets/ESO required; no plaintext secrets in GitOps. |
| "Rollback plan can be improvised" | Feature flag kill-switch and ISO 8601 cleanup target per slice. |

## Failure Modes

- **Unsigned dependency or artifact**: release promoted without Cosign/SLSA attestation. Mitigation: enforce fail-closed Kyverno / registry verification gate.
- **SBOM drift**: static SBOM falls behind shipped layers. Mitigation: regenerate on every CI build and verify digest parity.
- **Unpinned transitive or floating action ref**: allows silent upstream hijack (`AST02`). Mitigation: audit 40-char SHAs + immutable lockfiles via `pip-audit` / `npm audit`.

## Security Guardrails (OWASP ASI)

- **ASI04 Supply Chain**: enforce SHA pinning (`AST02`), publisher provenance, and `UNSIGNED-UNDEPLOYABLE` SLSA L3 Cosign verification across packages, models, skills, and MCP servers.
- **ASI05 RCE Guard**: run SBOM/signing inside hermetic SHA-pinned CI environments rather than mutable build runners.
- **ASI07 Inter-Agent Communication**: pass supply-chain proofs strictly via `contracts/schemas/deployment-plan.json`.
- **ASI09 Human-Agent Trust Exploitation**: forbid unproven VEX `not_affected` claims; attach reachable call-graph evidence.

## Related Skills

- **setup-deployment**: wire SBOM and Cosign attestations as mandatory rollout gates
- **manage-secrets**: store non-keyless signing keys or registry credentials safely
- **security-audit**: correlate SBOM/VEX findings with trust-boundary threat audits
- **threat-model-system**: align L7 MCP & supply-chain threat findings with SLSA controls
- **configure-ci-cd-pipeline**: enforce SHA pinning and OIDC keyless signing in CI