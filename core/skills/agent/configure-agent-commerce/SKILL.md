---
name: configure-agent-commerce
description: Implements agentic commerce standards — x402 and Stripe's Machine Payments Protocol (MPP) for HTTP 402 machine payments, the Universal Commerce Protocol (UCP) for agent checkout, the Agentic Commerce Protocol (ACP), and Google's Agent Payments Protocol (AP2) for delegated purchase authorization — to make a service billable and discoverable by AI agents. Use when adding agent-to-agent payment, delegated purchase authorization, or agentic commerce directory registration to a web service.
allowed-tools: ['read_file', 'write_file', 'edit_file', 'create_file', 'search_code', 'run_tests', 'run_linter', 'run_build', 'fetch']
version: 1.0.0
---

# Configure Agent Commerce

Use this skill when integrating agent-driven checkout and commerce discovery flows using agentic standards: the x402 HTTP payment protocol, Stripe's Machine Payments Protocol (MPP), the Universal Commerce Protocol (UCP), the Agentic Commerce Protocol (ACP), and Google's Agent Payments Protocol (AP2).

See `references/agent-commerce-patterns.md` for detailed protocol descriptions, extended process, payment flows, and identity patterns.

## Protocol Landscape (2026 — correct names and layering)

These standards are complementary layers, not interchangeable, and they do not interoperate — select by layer and document the choice:

- **MCP** (Anthropic / AAIF-Linux Foundation): the tool/data discovery plane underneath commerce; it never moves money itself.
- **UCP — Universal Commerce Protocol** (Google + Shopify): agent product discovery, capability negotiation, and checkout. (Note: UCP is *not* "User Context Protocol".)
- **ACP — Agentic Commerce Protocol** (OpenAI + Stripe): agent checkout over existing card rails; shipped in ChatGPT.
- **MPP — Machine Payments Protocol** (Stripe + Tempo/Paradigm) and **x402** (Coinbase + Cloudflare): HTTP 402 machine-payment settlement (fiat, cards, and stablecoins).
- **AP2 — Agent Payments Protocol** (Google; FIDO Alliance-governed): payment-agnostic authorization/mandate layer proving a user delegated a purchase to an agent.

## Core Rules

- Adhere strictly to the x402 and Machine Payments Protocol (MPP) metadata requirements.
- Expose agent checkout via the Universal Commerce Protocol (UCP) at the documented path; resolve user delegation limits and preferences through an AP2 mandate / delegated-authorization context, not by conflating it with UCP.
- Never expose payment credentials or secret keys — only reference identifiers and public metadata.
- x402 responses must return HTTP 402 carrying the payment requirements in the `PAYMENT-REQUIRED` header and JSON body. There is no `WWW-Authenticate` challenge in x402 — do not invent one.
- Use the x402 v2 header names: `PAYMENT-REQUIRED` (server challenge), `PAYMENT-SIGNATURE` (client credential), `PAYMENT-RESPONSE` (server receipt). The v1 `X-PAYMENT` header was **client-sent** and is deprecated; never emit it from the server.
- Verify the ACP and UCP discovery surfaces against the current published specs before wiring them — ACP is defined by REST endpoints, not by a well-known manifest (see Discovery Surfaces below).
- do not bind the programmatic flow to human-centric checkout interfaces or Stripe-specific SDK redirects
- treat every payment proof, mandate, and checkout session as a signed artifact; verify the signature against the issuer's published keys before granting access (OWASP ASI04 / ASI07)
- never log full payment credentials, mandate contents, or PII; classify any output through `data-classification.yaml` and redact restricted fields
- confirm the agent customer is operating under a verified identity (DID or scope-bound token) before honoring delegated purchase authority; reject anonymous or unverified agents at the mandate layer (OWASP ASI03)
- **Rail selection is a per-transaction decision**: x402 (stablecoin, HTTP-native, min ~$0.01, EVM/Solana) vs MPP/Shared Payment Tokens (card rails via Stripe, min $0.50, Link Agent Wallet issuer). Choose by buyer capability and settlement preference; 2027 convergence runs x402-as-transport with card-rail settlement options (Visa/Mastercard sit inside the x402 Foundation alongside Stripe/Adyen/Google)
- **Execution-time authorization (IETF execution-finality alignment)**: a signed instruction is not settlement, and tool selection is not execution — every consequential payment must pass a server-side authorization check at execution time (amount against mandate, velocity against limit, idempotency against replay cache), never solely at tool-selection time
- Enforce agent-spend guardrails by default: per-agent transaction caps, daily/velocity budgets, human-in-the-loop confirmation above thresholds, and settlement-attestation logging with refund/cancellation receipt retention

**Pack-local conventions (not protocol requirements).** The DID + JWT identity pattern below is a reasonable engineering default, but it is *not* mandated by ACP, UCP, MPP, x402, or AP2. Adopt it only when the repo has no existing agent-identity scheme, and document it as a local decision:

- resolve agent customer identity through a cryptographically signed JWT with the `sub` claim set to the agent DID

## When to Use

- Adding paywall or metered access for AI agents (agent-to-agent billing via x402)
- Integrating agent payment settlement over fiat, cards, or stablecoins (Stripe MPP, x402)
- Exposing agent checkout (discovery → capability negotiation → checkout) via UCP
- Resolving delegated purchase authority (spending limits, mandates) via AP2 / delegated-authorization context
- Making a service discoverable in agentic commerce directories via ACP

## Suggested Process

1. **Define commerce scope**: Identify paywalled, free, and UCP-gated endpoints.
2. **Set up x402 paywall**: Implement `402 Payment Required` with valid payment manifest (accepted tokens, amounts, networks).
3. **Implement MPP endpoint**: Mount handler to receive and verify token payment proofs.
4. **Mount checkout + delegation endpoints**: Expose UCP checkout at spec path; resolve AP2 mandate/delegated-authorization context.
5. **Expose discovery surfaces**: Publish `/.well-known/ucp` for UCP; mount ACP REST endpoints (`/checkout_sessions`, `/agentic_commerce/delegate_payment`) plus product feed.
6. **Validate agent-side flow**: Test full payment cycle — 402 request → manifest → payment → retry with proof → resource.
7. **Review security posture**: Server-side payment proof validation, scoped non-transferable UCP tokens.

## Checklist

- [ ] x402 endpoints return `402 Payment Required` with requirements in the `PAYMENT-REQUIRED` header and body; no `WWW-Authenticate` header is emitted.
- [ ] x402 v2 header names are used end to end (`PAYMENT-REQUIRED`, `PAYMENT-SIGNATURE`, `PAYMENT-RESPONSE`); the server never emits `X-PAYMENT`.
- [ ] Payment requirements include accepted schemes, amounts in smallest asset units, and network IDs.
- [ ] MPP endpoint verifies payment proof server-side before granting access.
- [ ] UCP (Universal Commerce Protocol) checkout endpoint is exposed; delegated-authorization (AP2 mandate) context correctly resolves consumer spending limits and preferences.
- [ ] Discovery surfaces match the current specs: `/.well-known/ucp` for UCP, REST endpoints plus product feed for ACP.
- [ ] API responses use correct media types for agent consumption (`application/json`).
- [ ] Client validation rejects malformed or replayed payment proofs; each signature is bound to one resource plus nonce.
- [ ] Paywalled vs free endpoints are clearly separated and not crossable.
- [ ] Agent identity scheme is either the repo's existing mechanism or the pack-local DID+JWT pattern, and the choice is documented as a local decision.

## Related Skills

- **configure-oauth-metadata**: Configure agentic authorization metadata — often prerequisite for UCP token validation.
- **manage-api-catalog**: Wire up linkset endpoints for commerce discovery alongside ACP.
- **configure-agent-headers**: Expose commerce discovery surfaces via HTTP Link headers.
- Companion reference: `references/acp-ucp-agent-commerce-manifest-specs.md`
- Companion example: `examples/ucp-commerce-manifest-and-endpoints.json`

## Output Contracts

Commerce configuration emits discovery and runtime artifacts; when the configuration produces structured data that another agent must consume or validate, emit:

- **`contracts/schemas/edge-deployment-spec.json`** for the deployable surface: which well-known paths are mounted (`/.well-known/ucp`, ACP REST endpoints, x402 handlers, MPP gateway), with their routes and content types.
- **`contracts/schemas/api-contract-spec.json`** for the per-protocol handler contracts (x402 challenge, MPP verify, UCP checkout, AP2 mandate verify), listing request/response schemas and auth requirements.
- For human-readable reports, emit a markdown summary of the protocols enabled, the discovery paths, and the security review checklist.

Skip structured emission for small repos where the same author both writes and consumes the config.

## Common Rationalizations

| Rationalization | Reality |
|---|---|
| "I'll delegate without checking scope" | Delegation without scope validation violates toolbox lock and boundary lock. |
| "The worker can infer context from my full chat history" | Workers receive zero assumed context; every task must be self-contained. |
| "Re-dispatch the reviewer immediately after the fix" | Confirm fix report includes covering tests, exact command, and raw exit-code-0 output first. |
| "Kill the worker now to clean up; I'll grab its diff later" | Merge or cherry-pick edits from share/branch workspaces and verify on root before calling kill. |
| "Let me pause and ask the user if I should run task 2" | Continue executing the approved plan; log minor calls as Ruling and stop only on 4 hard stop conditions. |

## Red Flags

- Delegating prohibited skills outside role toolbox
- Skipping contract validation on returned artifacts
- Assuming worker has prior conversation context
- Accepting failed delegations without retry/escalation
- Not tracking token usage and model for cost observability

## Failure Modes

- **Wrong header name**: a deployment emits the legacy `X-PAYMENT` server-side. Mitigation: every server response uses v2 header names (`PAYMENT-REQUIRED`, `PAYMENT-RESPONSE`); the client only sends `PAYMENT-SIGNATURE`.
- **Discovery path drift**: an agent scanner hits a path that does not match the current spec. Mitigation: verify discovery paths against the current published spec before each deploy; treat the spec as the source of truth.
- **Mandate reuse**: an AP2 mandate is replayed against a different purchase. Mitigation: bind each mandate to a specific resource and nonce; reject reuse.
- **Credential emission**: a payment proof or token is logged or returned in a response body. Mitigation: classify outputs with `data-classification.yaml`; redact restricted fields before logging.
- **Spec conflation**: UCP (checkout) is mixed with AP2 (delegated authorization). Mitigation: keep the two layers separate; UCP negotiates capabilities, AP2 resolves spending limits.

## Security Guardrails (OWASP ASI)

- **ASI03 Identity & Privilege Abuse**: every payment or checkout call must be tied to a verified agent identity (DID or scope-bound token); reject anonymous or unverified agents.
- **ASI04 Supply Chain**: payment libraries and protocol SDKs must be schema-validated against the expected manifest before use; treat unknown versions as untrusted.
- **ASI05 RCE Guard**: never construct payment URLs, callback handlers, or signing inputs from external or user-supplied content without strict schema validation.
- **ASI07 Inter-Agent Communication**: payment proofs, mandates, and checkout sessions are untrusted inputs from the receiving endpoint's perspective; require signature verification at every boundary.
- **ASI09 Human-Agent Trust Exploitation**: surface spending limits and mandate boundaries honestly in user-facing copy; do not hide them to obtain faster sign-off.