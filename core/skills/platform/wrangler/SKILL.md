---
name: wrangler
description: Develop, configure, and deploy Cloudflare Workers via Wrangler CLI and wrangler.jsonc bindings (KV, R2, D1, Vectorize, Queues, Workflows, Secrets). Use when managing Worker projects, types, or deploys.
version: 1.0.0
allowed-tools: ['read_file', 'write_file', 'edit_file', 'create_file', 'search_code', 'run_tests', 'run_linter', 'run_build', 'wrangler_deploy', 'execute_command']
---

# Wrangler

Cloudflare Workers CLI for developing, testing, deploying, and managing Workers, Pages, Bindings, Secrets, and Edge Infrastructure.

Your knowledge of Wrangler CLI flags, config fields, and subcommands may be outdated. **Prefer retrieval over pre-training** for any Wrangler task.

## When to Use

- setting up a new **Workers + Static Assets** project (`assets.directory`, `run_worker_first`) or migrating from legacy Pages
- deploying to staging or production environments using versioned rollouts (`wrangler versions upload` / `wrangler deployments create`)
- managing isolated per-branch **Worker Previews** (`npx wrangler preview`) with project-local Wrangler `4.145.0+`
- managing versioned secrets, environment variables, and binding declarations
- generating up-to-date TypeScript declarations via `wrangler types`
- configuring bindings (KV, R2, D1, DO, Hyperdrive, Vectorize, Queues, Workflows, Containers, Assets, AI Gateway)

## Core Rules

- **JSONC-CONFIG-DEFAULT**: Always prefer `wrangler.jsonc` over TOML; maintain comments and schema links.
- **COMPAT-DATE-PINNING**: Pin `compatibility_date` to an explicit recent stable date ($\ge \text{2026-09-23}$); never use unpinned or future dates.
- **DUAL-OBSERVABILITY**: Mandate dual observability in configuration: `"observability": { "enabled": true, "traces": { "enabled": true } }`.
- **TYPES-SYNC**: Always regenerate TypeScript types with `wrangler types` following binding or migration changes; hand-written `Env` interfaces are prohibited.
- **GITIGNORE-SECRETS**: Never commit `.dev.vars` or `.env` files; enforce inclusion in `.gitignore`.
- **SECRET-VERSIONING**: In Wrangler v4, `wrangler secret put` immediately creates a new deployment version; never pass secret values via CLI command flags.
- **LOCAL-DEV-DEFAULT**: In Wrangler v4, `wrangler dev` defaults to local emulation; use `--remote` explicitly when binding against real cloud resources.
- **VERSION-THEN-DEPLOY**: Upload a new Version independently (`wrangler versions upload`), then promote separately (`wrangler deployments create`) for rolling canary splits and instant rollback.
- **PREVIEW-ISOLATION**: Isolated branch previews (`npx wrangler preview`) require project-local Wrangler `4.145.0+`; configure resource isolation so preview workers never mutate production D1/R2/KV databases.

## Retrieval Sources

| Source | How to retrieve | Use for |
| :--- | :--- | :--- |
| Wrangler Documentation | `https://developers.cloudflare.com/workers/wrangler/` | CLI commands, flags, migration guides |
| Configuration Reference | `https://developers.cloudflare.com/workers/wrangler/configuration/` | `wrangler.jsonc` fields, bindings, syntax |
| Wrangler Config Schema | `node_modules/wrangler/config-schema.json` | Config fields, binding shapes, allowed values |
| Cloudflare Docs | Search tool or `https://developers.cloudflare.com/workers/` | API reference, compatibility dates/flags |

## Suggested Process

1. Verify Wrangler CLI installation (`wrangler --version`) and project-local dependency resolution ($\ge 4.145.0$).
2. Author or update `wrangler.jsonc` declaring `assets` (for Workers + Static Assets), required bindings, dual observability, and pinned compatibility date.
3. Generate up-to-date TypeScript bindings using `wrangler types`.
4. Run local development via `wrangler dev` (or `wrangler dev --remote`), or spin up an isolated branch environment via `npx wrangler preview`.
5. For production rollouts, run `wrangler versions upload`, verify preview URLs, and promote via `wrangler deployments create`.

## Checklist

- [ ] Configuration is defined in `wrangler.jsonc` with valid schema declarations.
- [ ] Compatibility date is explicitly pinned ($\ge \text{2026-09-23}$).
- [ ] Dual observability (`observability.enabled` and `observability.traces.enabled`) is configured.
- [ ] TypeScript types are regenerated via `wrangler types`.
- [ ] Secrets are managed via `wrangler secret put` (not committed in `.dev.vars` or repo files).
- [ ] Local storage testing matches the simulation paths under `.wrangler/`.
- [ ] Deployments follow the version-then-deploy promotion workflow with rollback paths verified.
- [ ] `edge-deployment-spec.json` emitted for handoff to Cloudflare Engineer or DevOps Engineer.

## Output Contracts

When this skill is invoked to plan or execute a deploy handoff, emit:

- **`contracts/schemas/edge-deployment-spec.json`** — capture the Wrangler configuration, bindings (KV/R2/D1/DO/queues), DNS/cache notes, deploy commands run, and rollback path. Set `produced_by_role` to `cloudflare-engineer`.

## Common Rationalizations


| Rationalization Thought | Reality |
|---|---|
| "Put API tokens or DB URLs in `[vars]` inside `wrangler.jsonc` just for staging." | Secrets belong strictly in `wrangler secret put` or `.dev.vars` (gitignored), never `wrangler.jsonc`. |
| "Edit dashboard bindings manually without syncing `wrangler.jsonc` and `wrangler types`." | Keep `wrangler.jsonc` and generated `worker-configuration.d.ts` as single source of truth. |
| "Deploy production Workers without matching compatibility date and environment targets." | Always specify explicit `--env` and verify tail logs + health probes post-deploy. |


## Red Flags


- Secrets or credentials placed in committed `wrangler.jsonc` `[vars]`
- Dashboard-only binding edits drifting from source `wrangler.jsonc` & `wrangler types`
- Deploying with default un-targeted `--env` or stale `compatibility_date`
- Skipping `wrangler tail` / error-rate verification after deployment


## Failure Modes

- **Wrangler v4 default surprise**: a CI runbook assumes `wrangler dev` defaults to `--remote`; in v4 it defaults to local. Mitigation: pass `--remote` explicitly; update CI runbooks.
- **Immediate secret deployment**: running `wrangler secret put` in v4 triggers a new version release unexpectedly. Mitigation: coordinate secret updates with version rollout plans.
- **Hand-written `Env` interface**: TypeScript bindings maintained manually drift from live cloud resources. Mitigation: run `wrangler types` after every configuration change.
- **Missing dual observability**: omitting trace telemetry disables distributed tracing across subrequests and DO RPC. Mitigation: enforce dual observability flags in `wrangler.jsonc`.
- **Direct unverified deploy**: executing `wrangler deploy` directly to production without testing preview versions. Mitigation: use `wrangler versions upload` followed by `wrangler deployments create`.

## Security Guardrails (OWASP ASI)

- **ASI03 Identity & Privilege Abuse**: secrets must be loaded via `wrangler secret put`; reject secrets in `wrangler.toml` or committed files.
- **ASI04 Supply Chain**: Wrangler CLI and any binding library must be schema-validated against the expected manifest; treat unknown versions as untrusted.
- **ASI05 RCE Guard**: never construct Wrangler config, bindings, or env values from external or user-supplied content without strict schema validation.
- **ASI07 Inter-Agent Communication**: the edge deployment spec is consumed by Cloudflare Engineer and DevOps Engineer; emit a structured contract for release audits.
- **ASI09 Human-Agent Trust Exploitation**: do not present a deploy as "safe" without a verified rollback strategy.

## Related Skills

- **workers-best-practices**: Review and implement Worker codebase design patterns and memory hygiene.
- **durable-objects**: Configure and deploy Durable Objects class instances and SQLite migrations.
- **agents-sdk**: Build stateful AI agents and durable workflows on Workers and Durable Objects.
- **debug-workers-edge**: Diagnose runtime execution failures and inspect live tail logs.