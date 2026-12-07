# Pack Status (post-6.0.0 comprehensive upgrade)

> **Authoritative Reference:** See [`HARNESS_CARD.md`](HARNESS_CARD.md) for the authoritative CAR + 38-dimension matrix and verified `file:line` locators.

**Validators:** 23/23 pass, 0 errors, 0 warnings.
**Catalog:** 40 roles, 199 skills (185 core + 14 overlay), 29 workflows, 63 contracts, 17 packs, 21 overlays.

## 0. Standards-2027 upgrade summary (5.1.0, 2026-10-15)

Grounded in five-track deep research (sources through October 2026):

- **A2A**: well-known URI corrected to `agent-card.json`; v1.0.x wire conventions (SCREAMING_SNAKE_CASE states, unified Part, `google.rpc.Status`, JCS+JWS card signatures, multi-tenancy); protocol floor v1.0.1; governance AAIF/Linux Foundation.
- **MCP**: stateless-era Core Rules (`server/discover`, `_meta`, MRTR, state handles, deprecation guardrails, CIMD before DCR removal after summer 2027); MCP Registry publishing; OWASP MCP Top 10 guardrails; WebMCP downgraded to watch-item.
- **Discovery**: three-tier well-known stack (agent-card.json / api-catalog RFC 9727 / ai-catalog.json) in `manage-api-catalog`.
- **Security**: OWASP AST10 skill-layer standard + 4 new locks (SKILL-PROVENANCE, IDENTITY-FILE-PROTECTION, EGRESS-ALLOWLIST, EXECUTION-TIME-AUTHZ) in `role-standard.md`; SLSA v1.2 tracks + unsigned-undeployable; WIMSE/NHI federation; full EU AI Act 2027-2028 runway.
- **Data**: ODCS v3.1.0 strings; catalog-as-control-plane; Iceberg v4 readiness; DuckDB v2.0; Text-to-SQL prevention recast as architecture (semantic-layer-first, MCP channel, `agent_accessible`); Apache Ossie; agent query costs in FinOps.
- **Platform**: Workers + Static Assets as the only greenfield target; Pages→Workers migration checklist; MCP-on-Workers (`createMcpHandler`); AI Gateway unified control plane; Astro v7 migration notes; `edge-deployment-spec.json` new fields (runtime_capabilities, edge_ai_integration, mcp_handler); OTel GenAI semconvs from dedicated repo (agent + MCP spans).
- **Content/SEO**: GEO/AEO reframed as AI-surface SEO; non-commodity gate; GEO over-optimization guard; repeated citation sampling; Gen AI report as first-class KPI; "Search generative AI features" eligibility check; spam-policy risk rules; llms.txt v2 with honest agents-only scoping; gen-AI visibility fields in `seo-weekly-board.json` + `content-handoff.json`; publish-log conventions extended.
- **Watch-items intentionally not rule-ified**: WebMCP primary spec, AI Catalog adoption votes, Flink Agents, "SLSA for data", AAIF memory WGs.

## 1. Things that pass every check

| Area | Status |
|---|---|
| Skills (185 core + 14 overlay) | 100% have `## Failure Modes` + `## Output Contracts` + `## Security Guardrails (OWASP ASI)` + `## Common Rationalizations` + `## Red Flags` |
| Roles (40) | 100% have `## Failure Modes` + OWASP + contract refs |
| Policies (3 YAML + 1 hook + 1 README) | `## Failure Modes` not applicable (YAML); README has Failure Modes |
| Workflows (29 core) | 100% have `### Failure Modes` + `### Output Contracts` + `### Security Guardrails (OWASP ASI)` |
| Adapters (4 dirs) | 100% have Standard 2026 footer + Failure Modes + Output Contracts + Security Guardrails |
| `core/adapter-parity.md` + `packs/README.md` | 100% Tier A upgraded |
| `core/*` READMEs (14) | 100% have Standard 2026 footer |
| `.cursorrules` | 100% has Standard 2026 footer |
| VERSION | `6.0.0` consistent across registry, cards, adapters, changelog |
| CHANGELOG | `[6.0.0]` entry complete |
| 17 pack manifests | All have version, schema_version, governance, includes, capabilities (incl. affiliate-cashback-team) |
| 40 agent cards | All regenerated, version 6.0.0, A2A 1.0 |
| A2A registry, ai-catalog, agent-card.json | All 6.0.0 / 1.1 |
| Generated artifacts (INDEX, role-skill-index × 2, INDEX_TIER1, capability-map) | All consistent |

*Active packs inventory (17):* `affiliate-cashback-team`, `b2b-catalog-team`, `b2b-golf-team`, `b2b-sport-team`, `content-sprint-team`, `data-analyst-team`, `data-warehouse`, `ecommerce-team`, `global-engineering`, `hugo-authority-team`, `hvac-content-team`, `landing-pages-team`, `laravel-ecommerce-team`, `livestream-team`, `mmo-growth-team`, `obj-team`, `real-estate-team`.

## 2. Things the validators do NOT check — possible follow-ups

### Tier A (substantive — could improve usability)

| # | Item | Effort | Why optional |
|---|---|---|---|
| 1 | Extract long role files (frontend-developer 630, business-analyst 621, qa-engineer 521, backend-developer 520, content-manager 520) | 1-2h | Not required by validator; the dense bullet format is appropriate for role files; references/ extraction is a known-quality improvement, not a Standard 2026 gap |
| 2 | Extract `Detailed Schema Descriptions` (404 lines) from `core/contracts/schemas/INDEX.md` | 30m | Same as above — currently a single source of truth; per-schema files would be a search improvement |
| 3 | Add OWASP ASI section to `core/observability/otel-genai.md` | 15m | Currently the OTel GenAI guide references ASI indirectly; explicit section would be consistency |

### Tier C (informational, not upgrade)

| # | Item | Note |
|---|---|---|
| 7 | 6 overlay skills not referenced in any core role's Primary/Supporting toolbox | Expected — overlay skills are loaded by project overlays, not by core roles |
| 8 | 6 schemas never referenced in markdown prose (a2a-jsonrpc-envelope, a2a-message, a2a-push-notification-config, a2a-task-cancel, agent-card, series-article) | Expected — these are wire-format / system schemas referenced by code paths and adapter tables, not by inline prose |
| 9 | 3-line stub READMEs across overlays (e.g. `overlays/ecommerce-microservices/rules/README.md`) | Stub placeholders; no content to upgrade |

## 3. Hard recommendations

**None.** The pack is at 100% Standard 2026 coverage for the four levels (Failure Modes, Output Contracts, Security Guardrails, Standard 2026 footer) across all skill, role, workflow, policy, adapter, root-doc, and overlay file types.

The 5 long role files and the 404-line Detailed Schema Descriptions are quality-of-life improvements, not Standard 2026 gaps. They are flagged for future refactors (e.g. when the file count grows or a reader asks for a single-source-of-truth review).

## 4. What is NOT a gap

- 23/23 validators pass with 0 warnings
- 0 duplicate headers
- 0 broken cross-references
- 0 missing Last updated footers
- 0 missing required sections
- 0 version-sync inconsistencies
- 0 policy inconsistencies
- 0 contract gaps
- 0 skill ownership conflicts
- 0 stale generated artifacts
- 0 dead policies (every action verb is in some role profile or denies by default)
