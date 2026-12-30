# Configure MCP - Extended Patterns & Procedures

> Companion reference for `core/skills/agent/configure-mcp/SKILL.md`

## 2026 MCP Production Patterns

### 2026: OAuth 2.1 + PKCE for HTTP Transport

1. **Configure OAuth 2.1 Authorization**: Set up the authorization server endpoint and token endpoint on the MCP gateway.
2. **Enforce PKCE**: Require code verifier and challenge parameters for the authorization flow. The client uses these parameters to generate a verification token without exposing client secrets.
3. **Document Auth in Server Card**: Reference the auth endpoints in `server-card.json`:
   ```json
   "auth": {
     "type": "oauth2",
     "grant_types": ["authorization_code"],
     "authorization_endpoint": "https://auth.example.com/oauth/authorize",
     "token_endpoint": "https://auth.example.com/oauth/token",
     "pkce": true
   }
   ```

### 2026: Streamable HTTP Transport

1. **Define Stateless Semantics**: Ensure the MCP server maintains no persistent session memory on the server side. Every tool invocation request must carry the tenant/auth token.
2. **Establish Stream Headers**: Require the client to set `Accept: text/event-stream` and `Content-Type: application/json`.
3. **Stream Chunks**: Stream response chunks back to the client using chunked transfer encoding, writing each tool progress update or output segment as a structured event message.

### 2026: Official MCP Registry Discovery

1. **Prepare Registry Manifest**: Package the server card, tool schemas, and capabilities into the registry submission schema.
2. **Register Server**: Submit the manifest to the Official MCP Registry.
3. **Verify Indexing**: Confirm the registry exposes the tools and schemas to registered client discovery services.

### 2026: Multi-Tenant MCP Pattern

1. **JWT Verification**: Intercept every incoming tool request at the gateway. Validate the JSON Web Token (JWT) in the `Authorization: Bearer <JWT>` header.
2. **Scope Context**: Extract the tenant ID and user scopes from the validated JWT payload. Inject this tenant context into the request context (`context.Context`).
3. **Enforce Isolation**: Ensure all database queries and tool actions are strictly scoped using the tenant context.
4. **Gateway Rate Limiting**: Apply token-bucket rate limiting at the gateway level based on the tenant ID and user ID extracted from the JWT.

## Extended Suggested Process

1. **Define server capabilities**: List all MCP tools the server exposes (e.g., `list_orders`, `assign_courier`, `get_product`). Each tool needs a `name`, `description`, and `inputSchema`.

2. **Build the server card**: Create `server-card.json` with the required structure:
   ```json
   {
     "name": "My Service MCP",
     "description": "MCP server for order management operations",
     "mcp_version": "2026-07-28",
     "transport": {
       "type": "http",
       "url": "https://api.example.com/mcp"
     },
     "capabilities": {
       "tools": {}
     }
   }
   ```
   Add optional fields: `icon`, `auth`, `resources`, `prompts` as needed.

3. **Place the server card**: For Cloudflare Workers + Static Assets (`wrangler.jsonc`), serve from the `GET /.well-known/mcp/server-card.json` route or `public/.well-known/mcp/server-card.json` (legacy Pages is maintenance-only).

4. **Verify content-type**: The server card must be served with `Content-Type: application/json`. Check this via `curl -I`.

5. **Mount WebMCP provider**: In the root layout component (e.g., `Layout.astro`, `_app.tsx`, `layout.tsx`), import and mount the WebMCP provider that calls `navigator.modelContext.provideContext()`. Ensure it runs client-side only (guard with `typeof window !== 'undefined'` if needed for SSR frameworks).

6. **Expose via Link header**: Configure a `Link: </.well-known/mcp/server-card.json>; rel="mcp-server-card"` header on the root response via `configure-agent-headers` so AI clients find the server card without a full crawl.

7. **Validate**: Scan the domain with `isitagentready.com`. Confirm the MCP server card check passes. Test tool invocation from an MCP client (e.g., Claude Desktop with the MCP extension, or a curl request to the transport URL).

## Output Format Reference

- `/.well-known/mcp/server-card.json` — server discovery metadata
- Root layout update: WebMCP provider component mounted globally
- Official MCP Registry submission manifest
- JWT authorization middleware and rate limiting config files

## Stateless Architecture Migration (MCP 2026-07-28)

The full migration reference (breaking change summary, what-is-changing table, migration steps, readiness checklist, governance note) lives in [`references/2026-07-28-migration.md`](references/2026-07-28-migration.md). Load that file when migrating an existing MCP server or reviewing a deployment against the `2026-07-28` revision.

## Related

- `core/skills/agent/configure-agent-skills/SKILL.md` — Set up the agent skills manifest — often deployed alongside MCP for capability routing.
- `core/skills/agent/configure-agent-headers/SKILL.md` — Expose the MCP server card via HTTP Link headers for passive discovery.
- `core/skills/agent/debug-identity-provider/SKILL.md` — Troubleshoot WorkOS and `isitagentready.com` scanner failures.
- `core/skills/agent/configure-oauth-metadata/SKILL.md` — Wire up the OAuth 2.1 + PKCE endpoints that the MCP server card references.
- `core/skills/agent/manage-agent-identity/SKILL.md` — Issue scoped, short-lived NHI credentials for MCP gateway access.