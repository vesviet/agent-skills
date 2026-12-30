---
name: configure-llms-txt
description: Create and validate root llms.txt and llms-full.txt manifests per llmstxt.org with agent discovery links. Use when publishing AI-readable site docs.
version: 1.0.0
allowed-tools: ['read_file', 'write_file', 'edit_file', 'create_file', 'search_code', 'fetch']
---

# Configure llms.txt

Use this skill to implement the `llms.txt` standard for any domain that serves documentation, APIs, or content that AI agents, LLMs, or automated tools should be able to discover and ingest efficiently.

## When to Use

- a site/API has AI agent interfaces
- optimizing for GEO / Agentic SEO
- implementing dual-audience doc standard
- creating llms.txt / llms-full.txt

## Core Rules

- **Placement**: host at `/llms.txt` at the root of the domain — not in a subdirectory; v2 additionally allows per-subpath `llms.txt` files covering everything beneath that path
- **Format**: strictly follow the llmstxt.org v2 (August 2026) Markdown structure: `# Project Name` → `> blockquote summary` → `## Sections` → `- [Title](url.md): one-sentence description`; no HTML, no nav chrome, no promotional copy
- **Token budget**: keep `/llms.txt` small and curated (in-context, not exhaustive); defer full text to `/llms-full.txt`
- **v2 link relations**: serve per-page Markdown twins (`page.html.md` or `page.md`) and emit `Link: </docs/page.md>; rel="alternate"; type="text/markdown"` plus `Link: </llms.txt>; rel="describedby"` on served HTML (or the HTTP `Link:` header) so agents discover the manifest and page-level Markdown without guessing URLs
- **Scope honestly — agents only, no Google effect**: llms.txt serves agent consumers (OpenAI, Anthropic, and Gemini all publish their own; Chrome Lighthouse audits for one as an agentic-browsing check) — Google Search explicitly ignores llms.txt (neither helps nor harms rankings); never present llms.txt as an AI-Overviews/AI-Mode ranking lever
- **Not a permissions file**: `llms.txt` manages discoverability — use `robots.txt` for access control; never conflate them
- **Automated maintenance via CI**: treat `llms.txt` as a living document; a CI pipeline must validate every linked URL resolves to a clean Markdown endpoint and auto-commit updates when docs change
- **DUAL-AUDIENCE LOCK**: for any system with AI agent interfaces, `llms.txt` is a mandatory deliverable; link `/.well-known/api-catalog` (RFC 9727), `/.well-known/agent-card.json` (A2A 1.0), `/.well-known/ai-catalog.json` (AI Catalog), and MCP server cards when present — HTML-only documentation without `llms.txt` is a documentation failure

## File Structure Specification (llmstxt.org)

### Minimal `llms.txt`

```markdown
# Project Name

> One-paragraph blockquote summary of what this project/site is, its purpose,
> primary audience, and key concepts. Written for LLM context ingestion —
> precise, factual, no marketing language.

## Key Sections

- [Getting Started](https://example.com/docs/getting-started): Installation and first steps
- [API Reference](https://example.com/docs/api): Full API endpoint documentation
- [Concepts](https://example.com/docs/concepts): Core architectural concepts
- [Changelog](https://example.com/changelog): Version history

## Agent Interfaces (when applicable)

- [Agent Card](https://example.com/.well-known/agent-card.json): A2A 1.0 agent discovery
- [API Catalog](https://example.com/.well-known/api-catalog): RFC 9727 API discovery
- [MCP Server](https://example.com/.well-known/mcp/server-card.json): MCP server card
```

See [`references/llms-txt-and-llms-full-txt-standard.md`](references/llms-txt-and-llms-full-txt-standard.md) for the unabridged `llms-full.txt` generation script, Astro/Next.js/Cloudflare Workers/Hugo snippets, and GitHub Actions refresh workflow.

## Suggested Process

1. **Generate `llms.txt` & Optional `llms-full.txt`**: author curated `public/llms.txt` at the domain root linking raw `.md` docs + agent endpoints (A2A, RFC 9727, MCP), and optionally concatenate Markdown sources into `public/llms-full.txt` (`Content-Type: text/plain; charset=utf-8`).
2. **Serve per Stack & Automate Refresh**: serve statically (`public/` for Astro/Next.js, `static/` for Hugo/Jekyll) or via route/Worker handler (`/llms.txt`), and trigger CI regeneration whenever `docs/**` or `content/**` change.

## Checklist

- [ ] `/llms.txt` accessible at domain root (not subdirectory)
- [ ] H1 heading = project/site name
- [ ] Blockquote summary is factual and machine-readable (no marketing language)
- [ ] All primary doc paths listed with accurate URLs
- [ ] Agent interfaces section present if system has `agent-card.json`, `api-catalog`, or MCP server
- [ ] `/llms-full.txt` generated if content volume > 50KB total
- [ ] `llms.txt` linked from `robots.txt` (recommended for discoverability)
- [ ] Automated CI update configured so `llms.txt` stays current on doc changes
- [ ] Verified: AI crawlers can access (no robots.txt block, no auth wall)
- [ ] Tested: fetch `curl https://yourdomain.com/llms.txt` returns valid content

## Output Format

- `/public/llms.txt` or `/static/llms.txt` — deployed at domain root
- `/public/llms-full.txt` — companion full-text (optional but recommended)
- Updated `robots.txt` with `llms.txt` reference

## Common Rationalizations

| Rationalization Thought | Reality |
|---|---|
| "Hand-write `llms.txt` once and forget about it as routes grow." | Dead links in `llms.txt` break AI doc discovery; validate link targets in CI on every doc change. |
| "Dump every marketing and legal page into `llms.txt`." | Noisy indexes dilute LLM retrieval; curate high-signal technical docs with crisp 1-line summaries. |
| "Skip `llms-full.txt` or serve raw HTML instead of Markdown." | Agents need clean UTF-8 Markdown endpoints without nav chrome or script bloat. |

## Red Flags

- `llms.txt` missing H1 title, blockquote summary, or curated Markdown link sections
- Listed URLs return 404, redirect to login walls, or serve raw unparsed HTML chrome
- Relative links break when fetched from root `/llms.txt` by external agents
- No CI check keeping `llms.txt` / `llms-full.txt` synchronized with live doc routes

## Failure Modes

- **`/llms.txt` not regenerated on doc change**: a doc is added but the AI-readable index is stale. **Mitigation:** regenerate `/llms.txt` and `/llms-full.txt` on every doc change; fail the CI on staleness.
- **External link rot**: a doc references a 404. **Mitigation:** run broken-link checker in CI; fail the build on 404.
- **Schema invalid**: the manifest is published with a malformed JSON. **Mitigation:** validate the JSON against the current schema; fail the build on schema mismatch.
- **Secret leaked in the manifest**: a token, customer id, or internal hostname is pasted into the manifest. **Mitigation:** run secret scan on every commit; reject the change on detection.

## Output Contracts

When the `llms.txt` / `llms-full.txt` change is consumed by an AI agent,
a doc site, or a CI gate, emit:

- **`contracts/schemas/documentation-handoff.json`** with the manifest path, the `schema_version`, the include/exclude list, and the validation timestamp.
- For human-readable reports, a markdown diff of the manifest is sufficient.

Skip emission for trivial manifest updates that do not cross a role boundary.

## Security Guardrails (OWASP ASI)

- **ASI04 Supply Chain**: external links in the manifest must be validated against the live target; treat 404s as a CI failure.
- **ASI05 RCE Guard**: never construct the manifest from external or user-supplied content without strict schema validation.
- **ASI07 Inter-Agent Communication**: the manifest is consumed by external AI agents; treat it as a public contract and review all changes before publish.
- **ASI09 Human-Agent Trust Exploitation**: do not present a manifest as "AI-ready" without a successful schema validation run.

## Related Skills

- **write-documentation**: produces the docs that `llms.txt` indexes
- **manage-api-catalog**: RFC 9727 API catalog should be linked from `llms.txt`
- **optimize-seo**: GEO/AEO strategy depends on `llms.txt` as a discoverability primitive
- **configure-agent-headers**: `agent-card.json` endpoint referenced in `llms.txt`
- Companion reference: `references/llms-txt-and-llms-full-txt-standard.md`
- Companion example: `examples/canonical-llms-txt-and-full-txt.md`