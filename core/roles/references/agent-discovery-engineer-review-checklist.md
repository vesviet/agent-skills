## Agent Discovery Engineer Review Checklist

This reference checklist provides operational checks for applicable discovery and registry capabilities. For each surface, record `verified`, `not implemented`, or `not applicable`, plus evidence and owner. Treat protocol requirements as mandatory only when the target service implements the corresponding capability and the governing specification/version has been verified; scanner results cover only the scanner's stated checks.

### Applicability Record

For the applicability record, include: surface, status (`verified` / `not implemented` / `not applicable`), evidence/command or reason, owner, and blocker or residual risk. Do not fail a service for a capability it does not expose. Do not mark a surface verified solely because a local schema validator passes when a live endpoint check is required.

### 1. Canonical `/auth.md` Specification Adherence
- **Exact Syntax & Header Conformance**:
  - `/auth.md` published at domain root using the exact `# Auth.md` top-level H1 header
  - document defines valid, live `register_uri` and `claim_uri` syntax matching governing RFC specifications:
    ```markdown
    # Auth.md
    
    ## Endpoints
    - register_uri: https://api.domain.internal/oauth/register
    - claim_uri: https://api.domain.internal/oauth/claim
    - authorization_servers:
      - https://auth.domain.internal/.well-known/oauth-authorization-server
    ```
  - authentication endpoints and documentation links verified as live and publicly resolvable (HTTP 200)
- **Machine Readability & Markdown Strictness**:
  - markdown structure strictly adheres to machine-parseable key-value blocks; ambiguous natural language descriptions in machine-read sections rejected
  - automated CI curl probes verify header casing and endpoint status before deployment

### 2. RFC 8414, RFC 9728 & RFC 8707 OAuth Discovery + CIMD (`SCHEMA-EXACT LOCK`)
- **Protected Resource & Authorization Server Metadata**:
  - `/.well-known/oauth-protected-resource` (RFC 9728) and `/.well-known/oauth-authorization-server` (RFC 8414) return valid JSON; protected APIs emit `WWW-Authenticate: Bearer resource_metadata="https://<domain>/.well-known/oauth-protected-resource"`
  - `agent_auth.skill` points to canonical `https://<domain>/auth.md`; `register_uri` and `claim_uri` verified
  - authorization metadata mandates PKCE support (`code_challenge_methods_supported` includes `S256`) and enables **Client ID Metadata Documents (CIMD)** (`client_id_metadata_document_supported: true` / `clientIdMetadataDocumentEnabled`) ahead of DCR (RFC 7591) deprecation
  - token endpoint auth methods (`token_endpoint_auth_methods_supported`) specify supported client authentication types explicitly (`private_key_jwt`, `tls_client_auth`)
  - rotating JWKS endpoints (`jwks_uri`) enforce cache TTL $\le 1\text{h}$ with automated zero-downtime key rotation
- **Resource Indicators (RFC 8707) Enforcement**:
  - authorization requests must specify the exact `resource` URI parameter matching the intended target API
  - wildcards or omitted resource parameters in cross-domain agent delegations rejected fail-closed

### 3. MCP Server Card, Registry & AI Catalog (when MCP is enabled)
- **Standardized Server Card Manifest & Registry**:
  - validate the endpoint and package registration against the currently applicable MCP specification/registry; record extension or scanner-compatibility status separately
  - cards advertise only transports, tools, and authentication actually supported by the server
  - AI Catalog entries reference only live, supported card types and canonical paths



- **Operational Telemetry (when exported and SLOs are agreed)**:
  - record discovery success/latency metrics against the service's agreed SLO; do not apply example PromQL thresholds as universal pass criteria

### 4. RFC 8288 HTTP Web Linking & Response Headers
- **Link Header Discovery Injection**:
  - root and API HTTP response headers inject RFC 8288 compliant `Link` headers pointing to discovery metadata:
    ```http
    Link: </auth.md>; rel="authorizing-agent", </.well-known/mcp/server-card.json>; rel="mcp-server-card", </.well-known/agent-card.json>; rel="agent-card"
    ```
  - `rel` types verified against IANA Link Relation registry; relative URIs resolve correctly across subdomains

### 5. A2A 1.0 Unified Part Specification & Schema Validation (`A2A-PART-UNIFIED-LOCK`)
- **Discriminated Union by Structural Property**:
  - all agent card definitions and A2A discovery endpoints strictly implement the A2A 1.0 unified Part specification
  - inter-agent metadata exchanges discriminate parts by member existence (`text`, `file`, `data`); legacy `kind` strings are prohibited:
    ```json
    // POSITIVE: A2A 1.0 Structural Discovery Payload
    {
      "agent_id": "discovery-agent-01",
      "supported_parts": ["text", "file", "data"],
      "registration_manifest": {
        "data": {
          "schema_uri": "contracts/schemas/compliance-report.json",
          "content": {"status": "ACTIVE", "registered_endpoints": 14}
        }
      }
    }
    ```
    ```json
    // NEGATIVE ANTI-PATTERN: Ambiguous String Discriminators (REJECT FAIL-CLOSED)
    {
      "parts": [
        {"kind": "discovery-card", "body": "unvalidated raw text"}
      ]
    }
    ```

### 6. SPIFFE/SVID Workload Federation & RFC 8693 Token Exchange (when cross-boundary workload identity is in scope)
- **Cryptographic Workload Identity & Down-Scoping**:
  - inter-agent service calls across cloud or cluster boundaries mandate mutual TLS (mTLS) with SPIFFE X.509 SVID certificates:
    `spiffe://cluster.internal/ns/agent-system/sa/agent-discovery`
  - delegation chains crossing trust domains execute RFC 8693 OAuth 2.0 Token Exchange with explicit audience attenuation and scope down-scoping:
    ```json
    {
      "grant_type": "urn:ietf:params:oauth:grant-type:token-exchange",
      "subject_token_type": "urn:ietf:params:oauth:token-type:access_token",
      "audience": "https://api.domain.internal/v1/discovery",
      "scope": "discovery:read registry:query"
    }
    ```
  - maximum token TTL clamped to $\le 1\text{h}$; automatic key rotation verified

### 7. Agentic Commerce Protocols (only when capability is implemented)
- **Machine-to-Machine Payment Standards**:
  - x402 v2 endpoints return HTTP `402 Payment Required` with challenge in `PAYMENT-REQUIRED` header + JSON body, accept signed proof in `PAYMENT-SIGNATURE`, and emit receipts in `PAYMENT-RESPONSE` (never emit legacy `X-PAYMENT` or `X-402-*` headers from server)
  - Stripe **MPP** (Machine Payments Protocol) verifies cryptographic proofs with idempotency + velocity caps
  - Google+Shopify **UCP** (**Universal Commerce Protocol**, `/.well-known/ucp`) handles product/checkout negotiation, OpenAI+Stripe **ACP** exposes REST checkout/payment feeds, and Google/FIDO **AP2** governs signed delegated purchase mandates (keep UCP checkout separate from AP2 authorization)

### 8. Content Negotiation, Content Signals & Web Bot Auth (only when supported by the service)
- **Markdown Negotiation & Content Signals**:
  - pages supporting agent reading respond to `Accept: text/markdown` with `Content-Type: text/markdown; charset=utf-8`, `Vary: Accept`, and token counts (`x-markdown-tokens`)
  - `robots.txt` declares explicit **Content Signals** (`ai-train`, `search`, `ai-input`) alongside `/llms.txt`
- **Web Bot Auth (RFC 9421)**:
  - authenticated bots sign HTTP requests via `Signature` / `Signature-Input` / `Signature-Agent` headers verified against JWKS directories published at `/.well-known/http-message-signatures-directory`

### 9. Public Metadata Sanitization & Live Domain Integrity (`NO-SECRETS LOCK` / `NO-DUMMY-DOMAIN LOCK`)
- **Zero Secrets in Public Discovery Files**:
  - discovery files (`auth.md`, well-known JSON, server cards) thoroughly audited to ensure zero private keys, API secrets, or OAuth client secrets are exposed
- **Live Resolvable Domains Only**:
  - for live deployments, reject placeholder domains and verify that advertised URLs are resolvable and controlled by the operator; for local examples, use clearly marked reserved placeholders and never treat them as deployment evidence

- **DNSSEC**:
  - verify signed records only when the zone policy or service requirement calls for DNSSEC; otherwise record not applicable with reason and owner

### 10. Tier 1 Manifest, Artifact Parity & Operational Evidence
- **Startup slice vs full catalog**:
  - role-scoped startup prompt slice is at most 5,120 bytes; measure the injected slice, not `INDEX_TIER1.json`
  - the complete manifest may exceed that limit; it must omit instruction bodies and pass schema, asset-reference, ordering, and digest validation
  - use disk-derived skill counts rather than fixed catalog numbers
- **Tier 1 freshness and digest evidence**:
  - run `python core/scripts/generate-tier1-index.py --check` to confirm generated Tier 1 freshness
  - run `python core/scripts/validate-discovery-manifests.py` to check schema, assets, and digests
- **Cross-artifact parity claims**:
  - name the exact artifacts compared and the command that compares them
  - Tier 1 freshness does not prove parity with `INDEX.md`, A2A registry, `ai-catalog.json`, or other indexes without a separate comparison gate
- **Conditional telemetry and DNS checks**:
  - discovery SLOs apply only when the service exports the required telemetry and an SLO is agreed; otherwise record not applicable and owner
  - DNSSEC checks apply when the deployed zone is expected to sign the relevant records; otherwise record status/reason rather than fail the whole checklist by default

### 11. Gate Review & Contract Conformance Verification Table
| Verification Gate | Target Invariant | Required Tool / Command | Pass Criteria |
| :--- | :--- | :--- | :--- |
| **Auth.md** | Canonical root path and required content when in scope | Local content check + deployment probe by owning role | `/auth.md`; evidence or not applicable |
| **Readiness Scanner** | Applicable scanner checks | Named scanner, timestamp, scope | Results/blockers recorded; no unsupported universal score claim |
| **Tier 1 Manifest** | Schema and digest correctness | `python core/scripts/validate-discovery-manifests.py` | Exit code 0 |
| **Tier 1 Freshness** | Generated manifest matches skill files | `python core/scripts/generate-tier1-index.py --check` | Exit code 0 |
| **A2A** | Card/contract conformance when A2A is in scope | `python core/scripts/validate-contracts.py` and `python core/scripts/validate-a2a-compliance.py` | Applicable checks pass; evidence recorded |
| **Public Metadata Secrets** | No secrets in public metadata | Repo-local secret scanner + human review | Findings resolved or documented |
| **DNSSEC** | Signed DNS records where zone policy requires it | `dig +dnssec` against authoritative nameservers | Pass or not-applicable reason/owner |
