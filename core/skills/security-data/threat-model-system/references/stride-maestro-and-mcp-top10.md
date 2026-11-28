# STRIDE, CSA MAESTRO 7-Layer & OWASP MCP Top 10 Reference

Reference architecture for `threat-model-system` integrating STRIDE, Cloud Security Alliance (CSA) MAESTRO, OWASP MCP Top 10 (MCP01–MCP10), and Post-Quantum Cryptography (PQC).

## 1. CSA MAESTRO 7-Layer Agentic Threat Matrix

| Layer | Scope | Primary Threats (MAESTRO / OWASP) | Mandatory Control |
| :--- | :--- | :--- | :--- |
| **L1: Foundation Models** | Base LLM, system prompt, weights | Prompt injection (`LLM01`), system leakage (`LLM07`), weight tampering | Delimiter isolation, canary tokens, signed checkpoints |
| **L2: Data Operations** | RAG chunks, vector DB, episodic memory | Context & memory poisoning (`ASI06`), PII leakage (`LLM02`) | Provenance tagging, quarantine on ingest/retrieve, DLP filters |
| **L3: Agent Frameworks** | LangGraph/runtime, loops, planners | Code exec (`ASI05`), infinite loop DoS (`LLM10`/`ASI08`) | Tier 2/3 sandbox isolation, hard step & token circuit breakers |
| **L4: Deployment Infra** | Containers, GPU nodes, secret stores | Container escape, metadata SSRF, multi-tenant leakage | `CAP_DROP=ALL`, gVisor/Firecracker, eBPF Tetragon, namespace SecretStore |
| **L5: Eval & Guardrails** | Judges, safety classifiers, HITL gates | Guardrail bypass, judge manipulation, approval fatigue (`ASI09`) | Calibrated Evals Triad, deterministic schema/PEP enforcement |
| **L6: Orchestration / A2A** | Multi-agent tasks, message buses | Spoofed peer messages (`ASI07`), confused deputy (`ASI03`) | SPIFFE mTLS, JWS-signed Agent Cards, RFC 8693 attenuated scopes |
| **L7: Ecosystem & MCP** | MCP servers, skills, plugin registries | Tool poisoning (`MCP03`), rug pulls (`MCP04`), shadow servers | SHA-pinned manifests, OAuth 2.1 PKCE `S256`, preflight AST scan |

## 2. OWASP MCP Top 10 (MCP01–MCP10) Verification Matrix

| ID | Threat | Fail-Closed Verification Rule |
| :--- | :--- | :--- |
| **MCP01** | Token Mismanagement & Secret Exposure | Zero plaintext tokens in prompts/logs; JIT secret injection |
| **MCP02** | Privilege Escalation via Scope Creep | Tool permissions scoped strictly per task & checked per call |
| **MCP03** | Tool Poisoning | Treat tool descriptions/errors as untrusted HTML/markdown data |
| **MCP04** | Software Supply Chain Attacks | Immutable 40-char Git SHA / digest pin + SBOM (`server.json`) |
| **MCP05** | Command Injection | Ban raw shell strings; validate args via Draft 2020-12 JSON Schema |
| **MCP06** | Context Injection | Strip delimiter-breakout tags and untrusted instructions from outputs |
| **MCP07** | Insufficient AuthN / AuthZ | Mandatory OAuth 2.1 (`S256` PKCE) + CIMD metadata validation |
| **MCP08** | Insufficient Audit / Telemetry | Emit OCSF-99001 / OTel trace spans per tool invocation |
| **MCP09** | Shadow MCP Servers | Block unapproved endpoints not in `mcp-tool-map.yaml` / registry |
| **MCP10** | Context Over-Sharing | Isolate tenant/session memory & enforce data-classification tiers |

## 3. Post-Quantum Cryptography (PQC) Readiness (NIST IR 8547)
- **FIPS 203 (`ML-KEM`)**: Enable `X25519MLKEM768` hybrid KEX on TLS 1.3 edge & internal gateways.
- **FIPS 204 (`ML-DSA`) & FIPS 205 (`SLH-DSA`)**: Prepare artifact/commit/signature agility ahead of 2030 RSA/ECDSA deprecation.
- **CycloneDX 1.6 CBOM**: Record every algorithm, key lifetime, rotation cadence, and owner prior to production sign-off.
