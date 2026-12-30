# Agent Skills — Engineering & Multi-Agent Pack

**Version 6.3.3** · Portable engineering standards, principal-level agent roles, modular skills, structured data contracts, and end-to-end workflows for AI coding assistants and autonomous multi-agent swarms.

> **Catalog**: **40 Roles** · **200 Skills** (186 Core + 14 Overlays) · **29 Workflows** · **63 JSON Schemas** · **17 Team Packs** · **21 Overlays**
> **Standards**: OWASP ASI01-10 · OWASP AST01-10 · EU AI Act Article 50 · A2A 1.0 · MCP 2026-07-28 · WCAG 2.2 · Core Web Vitals INP  
> **Navigation**: [Master Index (`INDEX.md`)](INDEX.md) · [Machine Registry (`role-skill-index.json`)](core/a2a/.well-known/role-skill-index.json) · [Contributing Guide](CONTRIBUTING.md) · [Changelog](CHANGELOG.md)

---

## Why Agent Skills?

Modern AI-assisted engineering shifts from ad-hoc prompting to **Context Engineering**, **PromptOps**, and **Autonomous Multi-Agent Swarms**:

- **Strict Role & Skill Boundaries**: 40 specialized roles with enforced Primary/Supporting Skill Toolboxes, architectural `*-LOCK` guardrails, and dedicated review checklists.
- **Contract-First Handoffs (A2A 1.0)**: Native Agent-to-Agent (JSON-RPC 2.0 / SSE) discovery and handoffs validated against 63 JSON Schema (Draft 2020-12) contracts.
- **Fail-Closed Policy Governance**: Machine-readable action boundaries (`core/policies/action-boundaries.yaml`), data classification, and OWASP ASI01–ASI10 guardrails.
- **Portable Core + Modular Overlays**: Keep `core/` 100% stack- and brand-agnostic while layering project- or domain-specific rules via `overlays/` and `packs/`.

---

## Measured Harness Proof

All metrics below are measured directly by local deterministic validators, CLI tests, and evaluation scripts on `agent-skills` **6.3.3** (see [`HARNESS_CARD.md`](HARNESS_CARD.md) for verified `file:line` locators across Control–Agency–Runtime and all 38 HARNESS-DB dimensions):

- **23 / 23 core pack validators pass** (`python core/scripts/validate-all.py --parallel`, exit `0`), governing **40 roles**, **200 skills** (`186` core + `14` overlay), **29 workflows**, **63 JSON schemas** (Draft 2020-12), **17 team packs**, **21 overlays**, and **100%** agent-skill standardization (`14/14`).
- **40 / 40 role action-boundary profiles pass `--strict`** (`python core/scripts/validate-policies.py --strict`, exit `0`).
- **0 / 200** skill AST/Lethal Trifecta security violations (`validate-skill-security.py`, covering `186` core + `14` overlay).
- **Max pairwise cosine `0.5237 < 0.72`** across **200** skills with **1.0 Top-3 recall** on both `tune` (`30`) and `holdout` (`30`) splits (`python core/scripts/validate-routing-collisions.py`).
- **17 / 17** golden prompt assets (**178** case pairs) and **42** behavioral pressure scenarios validated (`validate-golden-evals.py`, `run-pressure-evals.py --self-test`).
- **91.0%–96.0%** skill-surface reduction via task-first presets (`review`: `8/200`, `-96.0%`; `security-audit`: `12/200`, `-94.0%`; `debug`: `10/200`, `-95.0%`; `backend-api`: `15/200`, `-92.5%`; `frontend-ui`: `18/200`, `-91.0%`; `architect`: `14/200`, `-93.0%`).
- **17 / 17** deterministic `--self-test` scripts pass, **25 / 25** npm CLI tests pass (`node --test tests/npm/cli.test.mjs tests/npm/cli-utils.test.mjs`), **1211** packaged files in `npm pack --dry-run`, and golden trace replay passes (`6` spans, `3` tool calls, `23,160` tokens, `$0.133`, `0` error spans).

---

## Quick Start

### 1. Install via npm (Node.js)

```bash
npm install @vesviet/agent-skills
npx agent-skills list --list-presets
npx agent-skills install --target cursor --preset review
npx agent-skills install --target claude --taxonomy frontend,gamedev
```

The CLI copies selected skills into your agent platform's skills directory
(`antigravity`, `claude`, `cursor`, `codex`, `zcode`, `generic`, or any directory via `--path`),
supports task-first presets (`--preset`) and per-repo `.agent-skills.yaml` (`--config`), and requires Node.js >= 20.
See [`docs/agent-install.md`](docs/agent-install.md) for non-interactive setup, runtime hooks, and verification commands, and [`HARNESS_CARD.md`](HARNESS_CARD.md) for the full CAR + 38-dimension evidence card.
Validations and generators remain Python-side (`requirements-dev.txt`).

### 2. Add to Your Repository

```bash
git submodule add <repo-url> agent-skills
```

### 3. Activate Your AI Agent / IDE

| Agent / IDE | Entrypoint / Adapter | Activation & Capabilities |
|---|---|---|
| **Google Antigravity** | [`adapters/antigravity/ANTIGRAVITY.md`](adapters/antigravity/ANTIGRAVITY.md) | `@role` & `@skill` routing, full A2A 1.0 lifecycle, JSON contracts |
| **Claude Code** | [`CLAUDE.md`](CLAUDE.md) + [`adapters/claude/CLAUDE_ADAPTER.md`](adapters/claude/CLAUDE_ADAPTER.md) | Auto-loads rules, roles, skills, and slash commands |
| **Cursor** | [`.cursorrules`](.cursorrules) + [`.cursor/rules/agent-skills.md`](.cursor/rules/agent-skills.md) | Auto-loads rules, roles, skills, workflows, and policy hooks |
| **OpenAI Codex** | [`AGENTS.md`](AGENTS.md) + [`core/codex/README.md`](core/codex/README.md) | Rules via `AGENTS.md`; per-skill manifests via `$skill-name` |
| **Kiro** | [`.kiro/steering/agent-skills.md`](.kiro/steering/agent-skills.md) | Always-on steering rules + policy/role/trace hooks |
| **Kilo Code** | [`AGENTS.md`](AGENTS.md) + [`.kilocode/rules/agent-skills.md`](.kilocode/rules/agent-skills.md) | Auto-loads rules, roles, skills, and workflows |
| **VS Code Copilot** | [`.github/copilot-instructions.md`](.github/copilot-instructions.md) + [`AGENTS.md`](AGENTS.md) | Workspace rules, role routing, and MCP integration |
| **Windsurf / Others** | [`AGENTS.md`](AGENTS.md) | Standard open `AGENTS.md` entrypoint |

---

## Repository Architecture

| Directory | Purpose | Documentation |
|---|---|---|
| [`core/rules/`](core/rules/README.md) | Always-on engineering rules, code standards, and commit/release safety gates | [Rules Guide](core/rules/README.md) |
| [`core/roles/`](core/roles/README.md) | 40 principal-level role definitions and 40 dedicated review checklists | [Roles Catalog](core/roles/README.md) |
| [`core/skills/`](core/skills/README.md) | 186 portable core skills organized across 22 engineering & domain categories | [Skills Inventory](core/skills/README.md) |
| [`core/workflows/`](core/workflows/README.md) | 29 multi-step, role-tagged standard operating procedures | [Workflows Index](core/workflows/README.md) |

**New in v6.3.0**: 7 native IDE plugin manifests, `core-10` & `frontier-minimal` presets, 7 ergonomic slash commands, `build-pr-evidence.py`, `compress-tool-output.py`, `bench-policy-guard.py`, `evolve-harness.py`, `rig-runner.py` (SQLite multi-harness rig)
| [`core/contracts/`](core/contracts/README.md) | 63 JSON Schema (Draft 2020-12) specifications for structured agent outputs | [Contracts Catalog](core/contracts/README.md) |
| [`core/policies/`](core/policies/README.md) | Zero-trust action boundaries, data classification, and execution sandbox specs | [Policies Guide](core/policies/README.md) |
| [`core/a2a/`](core/a2a/README.md) | A2A 1.0 JSON-RPC/SSE protocol specs, `.well-known` discovery, and 40 Agent Cards | [A2A Architecture](core/a2a/README.md) |
| [`core/prompts/`](core/prompts/README.md) | Golden prompt evaluation suites and PromptOps lifecycle assets | [PromptOps Guide](core/prompts/README.md) |
| [`overlays/`](overlays/README.md) | 21 optional stack, project, and domain extensions (14 overlay skills) | [Overlays Index](overlays/README.md) |
| [`packs/`](packs/README.md) | 17 ready-to-deploy team manifests combining `core/` with targeted `overlays/` | [Team Packs](packs/README.md) |

---

## Core Catalog Overview

### 1. Skills by Domain (200 Total: 186 Core + 14 Overlays)

Full searchable inventory: [`core/skills/README.md`](core/skills/README.md)

| Domain Group | Categories & Representative Capabilities |
|---|---|
| **Agent & AI Systems** | **`agent`** (25), **`ai`** (2), **`ai-agent`** (3) — A2A 1.0 protocol, graph orchestration, context compaction, semantic memory, MCP server architecture, skill TDD (`author-agent-skills`), vLLM v1 inference (`deploy-vllm-inference`) |
| **Software Engineering** | **`foundation`** (24), **`backend`** (9), **`frontend`** (17), **`mobile`** (2), **`repo-ops`** (5) — API endpoints, auth, Postgres optimization, UI components, design systems, systematic debugging, 6-property verification (`verify-formal-properties`), code/service review |
| **Cloud & Platform** | **`platform`** (20), **`security-data`** (14) — AWS OpenTofu/Crossplane (`aws-infrastructure`), EKS Karpenter (`deploy-aws-eks-workloads`), Cloudflare Workers/DO, GPU FinOps, LLM gateway, MAESTRO threat modeling, Sparrow SAST audit readiness, AI red-teaming & incident containment |
| **Product, Business & QA** | **`product`** (7), **`business`** (3), **`meetings-analysis`** (3) — continuous discovery, DEEP backlog & DoR/DoD, Monte Carlo P85, RICE/WSJF roadmaps, SaaS metrics, BABOK requirements elicitation, story mapping, panel reviews |
| **Specialized Verticals** | **`gamedev`** (20), **`commerce`** (6), **`content`** (6), **`seo`** (2), **`mmo`** (8), **`legal-compliance`** (3), **`education`** (5), **`document`** (4), **`documentation`** (3) |

### 2. Standard Workflows (29 Procedures)

Full workflow specifications: [`core/workflows/README.md`](core/workflows/README.md)

| Category | Workflows |
|---|---|
| **Engineering Delivery** | - `/add-new-feature` · - `/feature-delivery` · - `/spec-driven-development` · - `/auto-delivery` · - `/browser-testing-with-devtools` · - `/accessibility-engineering` · - `/bug-fix` · - `/refactoring` · - `/code-review` · - `/qa-validation` · - `/dependency-upgrade` |
| **Platform & Operations** | - `/setup-new-service` · - `/build-deploy` · - `/service-review-release` · - `/troubleshooting` · - `/hotfix-production` · - `/revert-deployment` · - `/security-incident-response` |
| **Data & Architecture** | - `/agent-a2a-delegation` · - `/tech-repo-review` · - `/data-migration` · - `/data-pipeline-incident` · - `/period-end-closing` |
| **Content, Growth & Education** | - `/content-publishing` · - `/content-audit` · - `/seo-content-lifecycle` · - `/seo-keyword-brief` · - `/mmo-campaign-lifecycle` · - `/curriculum-delivery` |

### 3. Modular Overlays (21 Extensions)

Full overlay documentation: [`overlays/README.md`](overlays/README.md)

| Tier | Overlays |
|---|---|
| **Stack Overlays (4)** | `astro-cloudflare` · `laravel-filament` · `go-microservices` · `r3f-stack` |
| **Project Overlays (7)** | `laravel-ecommerce` · `b2b-factory-catalog` · `b2b-catalog-golf` · `b2b-sport-catalog` · `obj-configurator` · `ecommerce-microservices` · `livestream-web` |
| **Domain Overlays (10)** | `hugo-authority-content` · `real-estate-content` · `hvac-authority-content` · `seo-publishing` · `ui-design-system` · `data-analyst-stack` · `data-warehouse` · `cad-projection` · `fintech-compliance` · `security-research` |

---

## Quality Gates & Verification

Run the automated validation suite after modifying rules, roles, skills, workflows, schemas, or overlays:

```bash
# Run all 23 core pack validators (rules, skills, roles, workflows, packs, overlays, A2A, schemas, policies, indexes, discovery, routing, pressure evals)
python3 core/scripts/validate-all.py

# Audit Tier-1 skill routing collisions and tune/holdout triggers
python3 core/scripts/validate-routing-collisions.py

# Regenerate A2A Agent Cards and Master Index after role or version updates
python3 core/scripts/generate-a2a-registry.py
python3 core/scripts/generate-index.py --check

# Sync installed Antigravity plugin (~/.gemini/config/plugins/agent-skills)
python3 core/scripts/sync-antigravity-plugin.py
python3 core/scripts/sync-antigravity-plugin.py --check

# Run the empirical pytest challenge suite
pytest tests/ -q
```

Last updated: 2026-12-03
