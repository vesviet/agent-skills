---
name: integrate-payment-gateway
description: Integrate or extend a payment gateway (Stripe, VNPay, PayPal, Momo, etc.) into an e-commerce application. Use when adding, replacing, or auditing a payment provider's checkout, refund, or webhook flow.
version: 1.0.0
allowed-tools: ['read_file', 'write_file', 'edit_file', 'create_file', 'search_code', 'run_tests', 'run_linter', 'run_build', 'fetch']
---

# Integrate Payment Gateway

Use this skill when a task requires connecting an application to a payment provider's API, including initial setup, webhook handling, refund flows, and PCI-DSS-compliant implementation.

## When to Use

- adding/replacing a payment provider
- auditing checkout, refund, or webhook flow
- Stripe, VNPay, PayPal, Momo, etc.
- payment integration in e-commerce
- **MPP/x402 programmatic agent payments**
- **BNPL messaging integration**
- **A2A Pay by Bank settlement flows**

## Core Rules

- never log, store, or return raw card numbers, CVV, or full PAN data — treat all card data as `restricted` per `core/policies/data-classification.yaml`; prefer **EMVCo Network Tokens** (Visa VTS, Mastercard MDES) with dynamic transaction cryptograms over raw PAN or gateway-specific tokens
- always use the provider's official SDK or API client; do not hand-roll raw HTTP calls to payment endpoints
- handle idempotency keys (UUID per transaction attempt) for all charge/capture operations to prevent double-billing
- **Webhook Signature Verification** (PCI DSS v4.0.1): compute HMAC over the **raw, unparsed request payload** before JSON parsing; use **constant-time comparison** (`crypto.timingSafeEqual` / `hmac.compare_digest`) to prevent timing side-channel attacks; reject any event with a timestamp older than 300 seconds to block replay attacks
- **Queue-First Webhook Ingestion**: return HTTP `200 OK` within **500 ms** after persisting the raw event — offload all state mutations to an async worker queue (Kafka, Cloudflare Queues, RabbitMQ); never perform heavy processing in the webhook handler synchronously
- enforce a **dual-write idempotency guard**: unique database index on `(provider, event_id, event_type)` combined with a distributed lock (Redis Redlock or Postgres Advisory Lock) during event processing to prevent duplicate state transitions
- store only tokenized references (e.g., `customer_id`, `payment_method_id`) — never raw payment credentials
- prefer dynamic payment methods (`automatic_payment_methods: { enabled: true }` in Stripe) over static backend payment method arrays
- support **HTTP 402 / MPP** programmatic machine payment challenges and off-session `SetupIntents` for autonomous agent checkout flows
- handle asynchronous clearing states (A2A bank transfers) via webhook state machine with inventory TTL lock during settlement pending
- **MPP Protocol** (Stripe + Tempo, Mar 2026): HTTP 402 flow — Request → 402 with payment requirements → Agent authorizes → Retry with credential → Verify → Return resource; Payment methods: Shared Payment Tokens (SPTs) for cards, stablecoins (USDC on Tempo), x402; Stripe integration: PaymentIntents API, `automatic_payment_methods: { enabled: true }`, off-session SetupIntents with `setup_future_usage: "off_session"`
- **x402 Protocol**: Internet-native HTTP-based payment standard for machine-to-machine; HTTP 402 with `payment-required` header (base64-encoded); Crypto: USDC on Base network, CDP facilitator (Coinbase Developer Platform); Stripe support: `2026-05-27.preview` API, `crypto` payment method, `mode: transaction_verification`; Deposit addresses: `POST /v1/crypto/deposit_addresses` (network=tempo)
- **BNPL & Subscription BNPL**: Messaging elements on PDP/cart (`stripe-payment-method-messaging`) with dynamic price/currency/country; Subscription BNPL for recurring payments; Flow: Initial installment → BNPL pays merchant → Subsequent payments via bank rails (ACH, A2A) or card rails
- **A2A Pay by Bank**: TrueLayer, Plaid, Stripe Pay by Bank; Lower fees than cards; Settlement state machine: `processing` → `pending` → `settled` webhooks; Inventory TTL lock during slow bank settlement
- **Stripe 2026 Roadmap**: Dynamic pricing for x402/MPP (Q3 public preview), Session payments for usage-based billing (Q3 public preview), Standalone 3DS (Q3 GA), Multi-account MCP (Q3 private preview), Shared Payment Tokens (Q4 GA US), Wero payments (Q4 private preview)

## Suggested Process

### 1. Clarify Integration Scope

Answer before building:

- which payment provider(s) are required?
- which flows: checkout, subscription, manual capture, refund, dispute handling, **MPP/x402 agent payments**, **BNPL**, **A2A**?
- what currency and locale requirements apply?
- is 3DS / SCA (Strong Customer Authentication) required?
- what is the test/live key management strategy?
- **MPP/x402 support needed for agentic commerce?**

### 2. Set Up Provider Configuration

- install the official SDK and pin the version
- configure environment-based keys (`STRIPE_SECRET_KEY`, `VNPAY_HASH_SECRET`, etc.) via `.env` — never hardcode
- configure webhook endpoints and register them with the provider dashboard
- set up idempotency key generation (UUID per transaction attempt)
- **MPP/x402**: configure crypto deposit addresses (`POST /v1/crypto/deposit_addresses`), CDP facilitator
- **BNPL**: configure messaging element with dynamic price/currency/country
- **A2A**: configure bank rails (TrueLayer/Plaid/Stripe Pay by Bank)

### 3. Implement the Payment Flow

- **create payment intent / order**: call the provider to initialize a transaction with amount, currency, and metadata
- **confirm / capture**: handle redirect or SDK confirmation; capture only after authorization succeeds
- **webhook handler**: verify signature → parse event → update order status atomically → return `200` quickly (offload side effects)
- **refund path**: expose a refund endpoint; pass original charge/transaction ID; log refund ID for audit trail
- **MPP/x402 flow**: HTTP 402 challenge → agent authorization → payment verification → resource return
- **BNPL messaging**: render on PDP/cart with dynamic pricing
- **A2A settlement**: webhook state machine with inventory TTL

### 4. Implement Error and Edge Case Handling

- map provider error codes to user-facing messages (do not expose raw gateway errors)
- handle card decline, insufficient funds, authentication required, network timeout distinctly
- implement retry logic with exponential backoff for transient network errors only — never retry a charge without user intent
- log payment events with metadata only (order_id, status, provider_event_id) — zero card data
- **MPP/x402 errors**: payment verification failure, crypto settlement timeout, facilitator errors
- **A2A errors**: settlement timeout, bank rejection, webhook state machine corruption

### 5. 2026 Payment Paradigms (Dynamic Methods, BNPL, A2A, MPP/x402)
- Enable `automatic_payment_methods: { enabled: true }` (no hardcoded method lists) and `stripe-payment-method-messaging` BNPL splits on PDP/cart.
- Manage A2A Pay by Bank webhooks (`processing` -> `pending` -> `settled`) with inventory TTL locks; answer non-interactive agent calls via HTTP `402` MPP/x402 (`npx mppx@latest validate`) or off-session `SetupIntents`.

### 6. Test and Validate
- Test against provider sandbox + Stripe CLI / `npx mppx@latest validate`, replay webhooks to prove idempotency, verify A2A/x402 state transitions, and confirm zero PAN/CVV leakage in logs.

## Red Flags

| Rationalization Thought | Reality & Risk | Positive Corrective Action |
| :--- | :--- | :--- |
| "Skip HMAC verification in dev/staging webhooks to move faster." | Unsigned handlers ship to prod and allow spoofed `payment_succeeded` events. | Verify raw-body HMAC with constant-time compare and `< 300s` replay window. |
| "Process fulfillment synchronously inside the webhook HTTP handler." | Gateway timeouts (`> 500ms`) trigger retry storms and duplicate order states. | Persist raw event idempotently, return `200 OK` within `500ms`, offload to queue. |
| "Retry POST capture automatically without an idempotency key." | Duplicate network attempts double-charge customers during transient blips. | Attach UUID idempotency keys per transaction attempt and DB unique guards. |
| "Store full PAN temporarily in Redis to help retry flows." | Immediately expands PCI DSS CDE scope and leaks `restricted` cardholder data. | Use hosted SDK tokenization / EMVCo Network Tokens; never touch PAN/CVV. |

## Checklist

- [ ] official provider SDK pinned, keys stored in env/vault, and `automatic_payment_methods: true` configured
- [ ] raw-payload HMAC webhook verification (constant-time, 300s replay check), `< 500ms` queue-first `200 OK`, and `(provider, event_id, event_type)` DB unique + distributed lock guard
- [ ] idempotency keys on all charge/capture calls, safe error mapping, and refund validation against original charge ID
- [ ] zero PAN/CVV in logs or responses (EMVCo Network Tokens + sandbox replay tested)
- [ ] BNPL messaging, A2A settlement webhooks + inventory TTL, and HTTP 402 MPP/x402 validated (`npx mppx@latest validate`) + webhook replay tested

## Common Rationalizations

| Rationalization | Reality |
|---|---|
| "Payment integration is simple" | Integrate-payment-gateway requires PCI DSS scope, webhook validation, idempotency. |
| "Checkout flow doesn't need testing" | Handle-checkout-flow with full test coverage including edge cases. |

## Failure Modes

- **Provider webhook signature not verified**: webhook handler accepts payload without verifying signature. **Mitigation:** verify signature against provider's public key on every call; reject unsigned webhooks.
- **Currency mismatch between cart and gateway**: cart total in one currency sent to gateway in another. **Mitigation:** validate currency on cart and gateway call; reject mismatched calls.
- **Refund issued without original charge lookup**: refund sent without verifiable original charge id. **Mitigation:** require original charge id on every refund call; reject refunds without matching charge.
- **PCI scope drift**: new field added to checkout that includes card data. **Mitigation:** review data flow before merge; require security review for new card-handling code.
- **MPP/x402 payment verification bypass**: agent replays payment credential. **Mitigation:** nonce-based verification, facilitator settlement confirmation before resource release.
- **Crypto payment settlement failure**: on-chain transaction fails but agent received resource. **Mitigation:** transaction verification mode, facilitator webhook confirmation before resource release.
- **A2A settlement timeout**: bank transfer stuck in pending. **Mitigation:** inventory TTL with background sweeper, configurable max wait time.
- **BNPL messaging mismatch**: incorrect installment amounts displayed. **Mitigation:** dynamic price/currency/country passed to element, server-side validation.
- **Webhook replay attack**: attacker resends old webhook. **Mitigation:** 300s timestamp rejection, idempotency key deduplication.
- **Queue-first ingestion backlog**: webhook handler overwhelmed. **Mitigation:** async worker scaling, dead letter queue for failed events.

## Output Contracts

When the payment integration is consumed by storefront, checkout, or fulfillment agents, emit:

- **`contracts/schemas/api-contract-spec.json`** describing the gateway endpoints, request/response shapes, and auth requirements (including MPP endpoints, HTTP 402 flows, x402 payment, BNPL elements, and A2A settlement webhook state machines).
- **`contracts/schemas/edge-deployment-spec.json`** when the integration is part of a coordinated deploy handoff.

Skip emission for local sandbox experiments that do not cross a role boundary.

## Security Guardrails (OWASP ASI)

- **ASI01 Goal Hijack**: a payment payload may try to reframe the order's amount or merchant. Validate against the declared cart and the merchant allowlist.
- **ASI03 Identity & Privilege Abuse**: payment endpoints must enforce authn/authz; reject anonymous or unscoped payment calls.
- **ASI05 RCE Guard**: never construct payment payloads, webhooks, or signing inputs from external or user-supplied content without strict schema validation.
- **ASI07 Inter-Agent Communication**: the gateway contract is consumed by storefront and checkout agents; emit a structured spec so each role can validate.
- **ASI09 Human-Agent Trust Exploitation**: do not present the integration as "PCI-compliant" without a real audit; surface the actual scope and the residual risk.

## Related Skills

- **handle-checkout-flow**: Orchestrate the full cart-to-confirmation flow that calls this skill
- **manage-order-fulfillment**: Update order status after payment confirmation
- **manage-secrets**: Rotate or audit gateway API keys
- **security-audit**: Review payment integration for PCI exposure
- **add-api-endpoint**: Scaffold the payment and webhook controller endpoints
- **configure-agent-commerce**: Implement x402 HTTP billing, MPP endpoints, and agent commerce registration
- Companion reference: `references/mpp-x402-and-webhook-security-specs.md`
- Companion example: `examples/resilient-webhook-and-mpp-handler.ts`

Last updated: 2026-11-08