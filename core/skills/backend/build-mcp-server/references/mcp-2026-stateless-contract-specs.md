# MCP 2026-07-28 Stateless Contract & Transport Specifications

Normative reference for `build-mcp-server`: stateless Streamable HTTP, `stdio` isolation, OAuth 2.1 + RFC 8707 audience binding, and SemVer tool contract governance.

## 1. Stateless Streamable HTTP & Routing Headers

- **No Server-Memory Sessions**: Every HTTP invocation carries explicit bearer context (`Authorization: Bearer ...`) and externalizes state to Redis/Postgres/Durable Objects.
- **Gateway Inspection Headers**: Clients/proxies attach `Mcp-Method: tools/call` and `Mcp-Name: <tool_name>` so WAF and rate limiters inspect calls without JSON-RPC body buffering.
- **`stdio` Safety Rule**: In local CLI/IDE `stdio` transport, route 100% of diagnostic/OTel logs to `stderr`; never write non-JSON-RPC bytes to `stdout`.

## 2. Schema-First & SemVer Versioning

- Author canonical **Zod** / **Pydantic v2** schemas with explicit bounds (`additionalProperties: false` / `strict()`).
- Never mutate required fields in-place on an existing tool name:
  - Additive optional fields -> increment server/tool **MINOR**.
  - Breaking input/output contract changes -> publish `tool_v2` (**MAJOR**) and run dual-version coexistence with telemetry verification before sunset.

## 3. Authorization & Mutation Gating

- Validate OAuth 2.1 JWT signatures, issuer, `aud` (RFC 8707 Resource Indicator), and per-tool scopes (`read:*` vs `write:*`).
- Destructive tools (`delete_*`, `transfer_*`, `deploy_*`) MUST reject anonymous callers and require an explicit confirmation token or human-in-the-loop mandate.
