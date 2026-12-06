---
name: threat-model-system
description: Conduct shift-left threat modeling using STRIDE-per-Element on trust-boundary DFDs, CSA MAESTRO 7-Layer Agentic Threat Modeling, OWASP MCP Top 10 (MCP01-MCP10) audits, blast-radius quantification, and CBOM/PQC FIPS 203-205 readiness checks. Use when designing new services, reviewing AI/agentic architectures, onboarding MCP servers, or signing off pre-build security models.
version: 1.0.0
allowed-tools: ['read_file', 'write_file', 'edit_file', 'create_file', 'search_code', 'run_tests', 'run_linter', 'run_build', 'execute_command']
---

# Threat Model System

Use this skill before design sign-off (Technical Architect ADR freeze) to expose exploit paths, trust-boundary gaps, MCP poisoning vectors, and cryptographic obsolescence early when remediation costs 10x less.

## When to Use

- designing new APIs, auth flows, multi-tenant stores, or edge/cloud topologies
- threat modeling autonomous AI agents, persistent memory/RAG stores, or multi-agent swarms
- onboarding remote/local MCP servers or third-party skills before CI/prod integration
- evaluating blast radius and Post-Quantum Cryptography (PQC) / CBOM agility ahead of build

## Core Rules

- **Shift-Left Design Gate**: complete threat modeling before Technical Architect ADR freeze; never defer until post-implementation pen-tests
- **STRIDE-per-Element on Trust-Boundary DFDs**: enumerate every client, edge, service, data store, and agent-to-tool crossing; evaluate Spoofing, Tampering, Repudiation, Info Disclosure, DoS, and Elevation of Privilege per element
- **CSA MAESTRO 7-Layer Agentic Architecture**: whenever LLMs or agents are in scope, assess all 7 layers: L1 Foundation Models, L2 Data/RAG Operations, L3 Agent Frameworks, L4 Deployment Infra, L5 Eval & Guardrails, L6 Orchestration & Inter-Agent A2A, L7 Ecosystem & MCP Supply Chain
- **OWASP MCP Top 10 (MCP01–MCP10) Audit**: verify OAuth 2.1 PKCE `S256`, short-lived NHI tokens, SHA-pinned server manifests (anti-rug-pull), untrusted tool-description sanitization, strict argument JSON Schemas, and zero shadow MCP endpoints
- **Quantify Blast Radius**: compute $\text{Impact} = \text{Data Tier} \times \text{Blast Scope (1--4)}$ across chained multi-tool exploit paths rather than isolated single-tool checks
- **PQC & CBOM Crypto-Agility**: inventory asymmetric algorithms in CycloneDX 1.6 CBOM and enforce hybrid TLS (`X25519MLKEM768`) + FIPS 203/204/205 migration readiness (NIST IR 8547)
- Full frameworks & PQC table: [`references/stride-maestro-and-mcp-top10.md`](references/stride-maestro-and-mcp-top10.md)

## Suggested Process

### 1. Map Data Flows & Trust Boundaries
Trace actors, entry points, credentials, persistent stores, and agent/MCP tool crossings (`examples/agentic-payments-threat-model.md`).

### 2. Run STRIDE + CSA MAESTRO 7-Layer Analysis
Apply STRIDE to deterministic components and MAESTRO L1–L7 + MCP01–MCP10 to agentic components. Quantify chained tool blast radius.

### 3. Validate Fail-Closed Mitigations & PQC/CBOM Inventory
Assign named owners, verifiable controls, and run `python3 scripts/audit_threat_model.py --input threat-model.json` to block unmitigated High/Critical findings or missing MAESTRO layers.

### 4. Emit Security Contract Before Build
Publish `contracts/schemas/security-audit.json` alongside `adr-spec.json` / `architecture-options.json` for Security Engineer sign-off.

## Red Flags

| Rationalization Thought | Reality & Required Action |
| :--- | :--- |
| "We already ran standard web STRIDE — skip MAESTRO and MCP checks." | Deterministic STRIDE misses RAG memory poisoning, agent goal hijack, and MCP rug pulls; assess all 7 MAESTRO layers cleanly. |
| "Just finish the sprint first and do threat modeling right before production deploy." | Retrofitting auth, SPIFFE mTLS, or privilege isolation post-build costs 10x and delays release; freeze threat model before ADR sign-off. |
| "Internal sub-agents and local MCP servers sit inside our VPC, so auth is optional." | Violates Agentic Zero Trust (`ASI07`, `MCP07`); enforce OAuth 2.1 PKCE, SPIFFE SVID attestation, and per-invocation checks. |
| "Evaluate each MCP tool individually — don't worry about combined tool chains." | Read-private + read-untrusted + outbound-send chains form the Lethal Trifecta (`AST03`); model composite multi-tool blast radius. |

## Checklist

- [ ] DFD enumerates all client, service, datastore, and agent-to-tool trust boundaries
- [ ] STRIDE-per-element completed across every boundary crossing
- [ ] All 7 CSA MAESTRO layers assessed when AI/agentic capabilities are in scope
- [ ] OWASP MCP01–MCP10 verified (SHA-pinned manifests, OAuth 2.1 PKCE, schema validation)
- [ ] Composite multi-tool blast radius quantified with fail-closed HITL/egress gates
- [ ] `audit_threat_model.py --input ...` passes cleanly with zero unowned High/Critical risks
- [ ] CBOM & hybrid-PQC path verified for long-lived cryptography (`NIST IR 8547`)

## Output Contracts

- **`contracts/schemas/security-audit.json`** — `audit_type: "architecture_review"`, severity-sorted findings with `exploit_path`, `blast_radius`, `owasp_ref`, and `asi_review` coverage

## Common Rationalizations

| Rationalization | Reality |
|---|---|
| "Security review later" | Threat model and OWASP ASI/ASVS checks required before any implementation slice. |
| "This data isn't sensitive" | All data classified per data-classification.yaml; PII/secrets never in logs. |
| "Supply chain scan is optional" | OWASP AST02 supply chain guard required; SBOM reachability analysis mandatory. |
| "I'll rotate secrets after deploy" | Secrets managed via ExternalSecrets/ESO; no hardcoded values ever. |
| "Red team exercise can wait" | AI red-teaming (prompt injection, model extraction) in pressure evals. |

## Failure Modes

- **Missing MAESTRO coverage**: agentic system reviewed with web-only threats. Mitigation: `audit_threat_model.py` fails closed when `agentic=true` omits any layer L1–L7.
- **Shadow or rug-pulled MCP**: unpinned third-party tool server mutates descriptions post-approval. Mitigation: pin immutable commit/SHA hashes and alert on manifest drift.
- **Risk accepted without owner**: High/Critical threats deferred vaguely as "backlog later". Mitigation: require explicit remediation or signed `accepted_risk` owner.

## Security Guardrails (OWASP ASI)

- **ASI01 Goal Hijack**: explicitly map indirect prompt-injection entry points across L2 Data/RAG and L7 MCP tool descriptions.
- **ASI03 Identity & Privilege Abuse**: prohibit shared static tokens in multi-agent/MCP threat models; mandate attenuated RFC 8693 / SPIFFE SVIDs.
- **ASI04 Agentic Supply Chain**: verify SHA-256 pinning and SLSA provenance for every skill, model weight, and MCP server in L7.

## Related Skills

- **security-audit**: execute full code/infra/runtime security reviews against audited findings
- **red-team-ai-system**: empirically test exploit paths uncovered in MAESTRO threat models
- **ai-risk-assessment**: classify EU AI Act risk tiers and NIST AI 600-1 risk categories
- **manage-agent-identity**: implement SPIFFE/SVID workload identities and JIT tokens
- **prompt-injection-defense**: harden L1/L2/L5 prompt and tool schema boundaries