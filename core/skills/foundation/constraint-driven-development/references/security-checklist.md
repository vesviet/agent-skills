# Security Checklist

Pre-commit, authentication, input validation, and OWASP Top 10 / ASI / ASVS mapping.

## Pre-Commit Gates (Run Locally)

```bash
# Secrets detection
gitleaks detect --source .

# Dependency audit
npm audit --audit-level=high          # Node
pip-audit --desc                       # Python
govulncheck ./...                      # Go
cargo audit                            # Rust

# SAST
semgrep scan --config=auto             # Multi-language
trivy fs --scanners vuln,secret,misconfig .
```

## Authentication & Authorization

- [ ] All endpoints require valid auth (Bearer token, mTLS, or API key)
- [ ] Token validation: signature, expiry, audience, issuer, scope
- [ ] PKCE enforced for all OAuth2 flows (`code_challenge_method=S256`)
- [ ] Refresh tokens: single-use, rotated, family revocation on reuse
- [ ] Session cookies: `HttpOnly`, `Secure`, `SameSite=Lax`, `__Host-` prefix
- [ ] Role-based access control checked per `action-boundaries.yaml`
- [ ] Zero-trust: every request independently authenticated/authorized

## Input Validation

- [ ] All external input validated at boundary (Zod, Pydantic, go-playground/validator)
- [ ] Allow-lists over deny-lists for enums, file types, MIME
- [ ] File uploads: type verified by magic bytes, size limited, stored outside webroot
- [ ] SQL: parameterized queries only; ORM raw SQL banned
- [ ] NoSQL: injection prevention via typed queries
- [ ] XSS: output encoding per context (HTML, JS, CSS, URL)
- [ ] SSRF: outbound requests allow-listed; no user-controlled URLs
- [ ] XXE: XML parsers configured with `FEATURE_SECURE_PROCESSING`

## OWASP Top 10 (2025) Mapping

| ID | Category | Mitigation |
|----|----------|------------|
| A01 | Broken Access Control (incl. SSRF) | RBAC + `action-boundaries.yaml`; deny by default; egress allow-list |
| A02 | Security Misconfiguration | Hardened defaults; no debug in prod; CSP headers |
| A03 | Software Supply Chain Failures | Signed artifacts; SBOM; SLSA provenance; sigstore; lockfiles pinned |
| A04 | Cryptographic Failures | TLS 1.3 only; AES-256-GCM; keys via KMS/ESO |
| A05 | Injection | Parameterized queries; input validation; output encoding |
| A06 | Insecure Design | Threat model per feature; spec-driven contracts |
| A07 | Authentication Failures | MFA; rate limiting; breached password check (HIBP) |
| A08 | Software or Data Integrity Failures | `npm audit`/`pip-audit`/`govulncheck`; integrity verification |
| A09 | Logging & Alerting Failures | Structured JSON logs; no PII/secrets; correlation IDs |
| A10 | Mishandling of Exceptional Conditions | Fail-closed error handling; bounded retries; circuit breakers |

## OWASP ASI (AI Security) Mapping

| ID | Threat | Mitigation |
|----|--------|------------|
| ASI01 | Goal Hijack | Cross-check against `feature-ticket.json`/`adr-spec.json` |
| ASI02 | Prompt Injection | `prompt-injection-defense` skill; input sanitization |
| ASI03 | Identity/Privilege Abuse | Task-scoped credentials; delegation chain verification |
| ASI04 | Supply Chain | SBOM reachability; sigstore signing; Socket.dev/Phylum |
| ASI05 | RCE Guard | Execution sandbox tiers (`core/policies/execution-sandbox.md`) |
| ASI06 | Memory Poisoning | Data-minimized payloads; context validation |
| ASI07 | Inter-Agent Comm | Structured A2A contracts; schema validation at boundaries |
| ASI08 | Cascading Failures | Blast radius matrix; fail-closed delegation handling |
| ASI09 | Trust Exploitation | Evidence-based verification; no claim-based approval |
| ASI10 | Model Theft | Rate limiting; watermarking; extraction detection |

## Secrets Management

- [ ] Zero hardcoded secrets in code, config, or CI variables
- [ ] ExternalSecrets Operator (ESO) + Vault/Secrets Manager
- [ ] Rotation policy: ≤90 days for API keys, ≤30 for DB creds
- [ ] Leak response: auto-revoke + incident report within 1h

## Supply Chain

- [ ] SBOM generated per build (Syft/CycloneDX)
- [ ] Reachability analysis (Endor Labs / Snyk Reachability)
- [ ] Signed artifacts (cosign/sigstore)
- [ ] Pin dependencies to exact versions (lockfiles committed)
- [ ] Renovate configured for automated PRs

## Related
- `core/policies/data-classification.yaml` — data handling rules
- `core/policies/action-boundaries.yaml` — role permission gates
- `core/policies/execution-sandbox.md` — sandbox tiers
- `core/scripts/validate-skill-security.py` — OWASP AST02 supply chain checks
- `references/definition-of-done.md` — quality gates
