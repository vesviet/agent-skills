# Skills Inventory

This directory contains the **portable core** skill inventory for the global engineering pack.

**Counts:** 186 portable core skills under `core/skills/` + 14 overlay skills under `overlays/*/skills/` = **200 total** (run `validate-skills.py` for the live total, and `validate-indexes.py` to confirm this line matches disk).

## Taxonomy

### Agent (25)

Agent operating discipline, orchestration, and agentic web standards:

- `agent-a2a-protocol`
- `agent-context-management`
- `agent-delegation`
- `agent-graph-orchestration`
- `agent-handoff`
- `agent-memory-compaction`
- `agent-model-routing`
- `agent-observability`
- `agent-panel-meeting`
- `agent-prompt-lifecycle`
- `agent-semantic-memory`
- `agent-tool-orchestration`
- `agent-quality-gate`
- `architect-mcp-server`
- `author-agent-skills`
- `decompose-agentic-system`
- `manage-agent-identity`

#### Agent Infrastructure & Agentic Web Standards (8)

Configuration and compliance skills for agentic-ready web presence (MCP, RFC 9727, x402, identity provider (WorkOS, Auth0, Okta)):

- `configure-agent-commerce`
- `configure-agent-headers`
- `configure-agent-skills`
- `configure-mcp`
- `configure-oauth-metadata`
- `debug-identity-provider`
- `manage-api-catalog`
- `manage-auth-md`

### AI (2)

High-throughput LLM inference serving, GPU resource allocation, and distributed acceleration:

- `deploy-vllm-inference`
- `openrouter-task`

### AI Agent (3)

Context engineering, token optimization, prompt injection defense, and empirical agent evaluation:

- `context-optimization`
- `agent-evaluation`
- `memory-hygiene`

### Foundation (24)

Cross-cutting portable skills:

- `accessibility-review`
- `ai-risk-assessment`
- `combinatorial-testing`
- `conduct-research`
- `constraint-driven-development`
- `create-migration`
- `design-review`
- `design-ux-flow`
- `discernment-nudge`
- `doubt-driven-development`
- `hostile-component-stress-testing`
- `incident-report`
- `incremental-implementation`
- `performance-profiling`
- `plan-technical-delivery`
- `playwright-evidence-qa`
- `refactor-legacy-code`
- `release-notes`
- `source-driven-development`
- `systematic-debugging`
- `verify-formal-properties`
- `webapp-server-runner`
- `write-product-brief`
- `write-tests`

### Meetings And Analysis (3)

- `meeting-review`
- `analyze-business-requirements`
- `analyze-data`

### Repo Ops (5)

- `navigate-service`
- `troubleshoot-service`
- `review-code`
- `review-service`
- `commit-code`

### Content (6)

- `audit-content`
- `design-content-strategy`
- `optimize-seo`
- `repurpose-content`
- `write-article`
- `write-copy`

### Document (4)

Binary document generation, manipulation, and validation:

- `docx`
- `pdf`
- `pptx`
- `xlsx`

### SEO (2)

Technical SEO audits, crawl budget diagnostics, and connected Schema.org graph engineering:

- `audit-technical-seo`
- `implement-schema-markup`

### MMO (7)

MMO/growth-ops skills with compliance notices; each maps to `REVIEW-SYSTEM LOCK` in the `mmo-engineer` role:

- `generate-mmo-content`
- `analyze-campaign-roi`
- `deploy-mmo-infrastructure`
- `deploy-depin-fleet`
- `create-automation-script`
- `manage-mmo-assets`
- `setup-tracking-system`

### Backend (9)

- `add-api-endpoint`
- `add-event-handler`
- `add-service-client`
- `build-mcp-server`
- `design-caching-and-locking`
- `implement-auth`
- `implement-structured-outputs`
- `optimize-postgres`
- `scaffold-new-service`

### Frontend (17)

- `add-page-route`
- `add-ui-component`
- `anti-ui-slop-finish-gate`
- `component-composition`
- `design-system-engineering`
- `frontend-micro-polish`
- `frontend-testing`
- `implement-ai-disclosure`
- `implement-view-transitions`
- `implement-webmcp`
- `integrate-api-client`
- `interactive-component-workbench`
- `setup-design-system`
- `setup-visual-regression`
- `design-md-specification`
- `motion-performance-engineering`
- `web-quality-audit`

### Game Development (20)

Real-time gameplay engineering, ECS architecture, game feel tuning, physics & camera systems, game AI, procedural generation, shaders, technical art, dynamic audio, performance profiling, and multi-platform publishing across 5 pillars:

- `integrate-game-engine` — Cross-engine lifecycle integration, deterministic asset imports, export presets, and headless CI test runners
- `develop-gameplay-systems` — Deterministic fixed-timestep gameplay loops, kinematic character controllers, hierarchical state machines, and combat mechanics
- `architect-ecs-systems` — Data-oriented Entity Component System (ECS) architecture, cache-friendly SoA memory layouts, archetypes, and parallel job systems
- `manage-scene-lifecycle` — Asynchronous scene streaming, additive level loading, deterministic object pooling, and leak-free memory/VRAM lifecycle management
- `implement-save-persistence` — Versioned save/load serialization, schema migration pipelines, cryptographic integrity checks, and cloud-sync conflict resolution
- `tune-game-feel` — Tactile game feel ("juice"), coyote time, input buffering, hit-stop micro-freezes, trauma-based screen shake, and accessibility toggles
- `configure-physics-collision` — Physics engine configuration, collision layer/mask matrices, Continuous Collision Detection (CCD), and non-allocating spatial queries
- `abstract-input-actions` — Cross-device input action abstraction, runtime control remapping, input chord/buffer queues, and controller haptics
- `direct-camera-systems` — Virtual camera orchestration, Cinemachine/PhantomCamera blending, dead-zone framing, spring-damper smoothing, and occlusion avoidance
- `author-game-ai` — Game AI architecture across Behavior Trees, Utility AI, GOAP, NavMesh pathfinding, steering behaviors, and time-sliced perception
- `design-procedural-generation` — Seeded deterministic procedural generation using Wave Function Collapse (WFC), BSP dungeons, cellular automata, and noise fields
- `build-game-ui-ux` — Resolution-independent HUDs, diegetic/spatial UI, focus-driven gamepad navigation, safe-area scaling, and rich-text localization
- `integrate-dialogue-narrative` — Branching narrative and dialogue trees (Ink, Yarn Spinner, Dialogic), quest state trackers, and localized voiceover lip-sync triggers
- `program-game-shaders` — Real-time HLSL/GLSL/Godot shader programming, PBR material pipelines, compute shaders, and full-screen post-processing passes
- `inspect-blender-rigs-motion` — DCC-to-engine skeletal rig validation, bone weight normalization, root motion extraction, retargeting, and glTF/FBX export hygiene
- `render-webgl-threejs` — WebGL2/WebGPU and Three.js browser rendering, instanced draw calls, KTX2/Draco compression, and GPU resource disposal
- `generate-game-assets-pipeline` — Automated 2D/3D asset conditioning, LOD chain generation, texture atlas packing, and provenance-gated AI asset pipelines
- `mix-dynamic-game-audio` — Interactive audio bus routing (FMOD, Wwise, native mixers), adaptive music stems, 3D spatial attenuation, voice stealing, and sidechain ducking
- `profile-game-performance` — CPU/GPU frame-time profiling, draw-call batching, memory allocation tracking, thermal throttling triage, and `performance-audit.json` emission
- `automate-game-publishing` — Reproducible multi-platform build automation, Steamworks Pipe/SDK integration, console/mobile store compliance, and crash symbol upload

> R3F/Three.js cluster (`debug-3d-scene`, `integrate-r3f-three-legacy`, `optimize-3d-assets`) migrated to `overlays/r3f-stack/skills/` in v4.0.0 per the stack-overlay naming rules.

> Note: `create-automation-script` is classified under MMO (`core/skills/mmo/`) — its stealth/CDP automation scripts serve growth-ops workflows, even though the underlying techniques are platform-level. See Domain Cluster Notes below.

### Mobile (2)

React Native, Expo, mobile performance, and store delivery:

- `deploy-mobile-app`
- `develop-mobile-app`

### Platform (20)

Delivery, runtime, Cloudflare-specific, cloud, and system infrastructure skills:

- `agents-sdk`
- `aws-infrastructure`
- `configure-ci-cd-pipeline`
- `deploy-aws-eks-workloads`
- `setup-deployment`
- `setup-gpu-finops`
- `setup-llm-gateway`
- `orchestrate-chaos-experiment`
- `supply-chain-security`
- `system-design`
- `wrangler`
- `debug-workers-edge`
- `debug-runtime-platform`
- `add-telemetry-instrumentation`
- `cloudflare-email-service`
- `durable-objects`
- `sandbox-sdk`
- `turnstile-spin`
- `web-perf`
- `workers-best-practices`

### Business (3)

Requirements elicitation, use case engineering, and traceability analysis:

- `elicit-requirements`
- `trace-requirements-impact`
- `write-use-cases`

### Product (7)

Product strategy, continuous discovery, backlog ownership, hybrid delivery forecasting, quantitative roadmap prioritization, SaaS unit economics, and user story mapping:

- `build-story-map`
- `conduct-product-discovery`
- `define-product-strategy`
- `manage-product-backlog`
- `manage-project-delivery`
- `model-saas-metrics`
- `prioritize-roadmap`

### Commerce (4)

E-commerce catalog, checkout, payment, and fulfillment:

- `integrate-payment-gateway`
- `handle-checkout-flow`
- `manage-product-catalog`
- `manage-order-fulfillment`

### Security And Data (14)

- `manage-secrets`
- `database-maintenance`
- `manage-vietnam-accounting`
- `prepare-sparrow-sast-audit`
- `red-team-ai-system`
- `respond-security-incident`
- `security-audit`
- `threat-model-system`
- `build-data-pipeline`
- `optimize-olap-database`
- `query-analytical-engine`
- `skill-preflight-ast-check`
- `prompt-injection-defense`
- `reverse-engineer-binary`

### Documentation (3)

- `configure-llms-txt`
- `write-documentation`
- `write-tech-radar`

### Education (3)

Teaching and curriculum:

- `design-learning-plan`
- `create-exercises`
- `grade-and-review`

### Legal Compliance (3)

Vietnam legal ecosystem governance, contract review, AI Law 134/2025 compliance, and legal opinion drafting:

- `manage-vietnam-legal`
- `audit-ai-compliance`
- `draft-legal-opinion`

Overlay-specific skills (site stacks, ICM, content data, R3F) live under `overlays/*/skills/` and are validated together with core.

## Skill Boundaries (quick reference)

| Topic | Primary skill | Escalate to |
| ----- | ------------- | ----------- |
| Deep discovery | `conduct-research` | Researcher role |
| Ad-hoc analysis / dashboards | `analyze-data` | Data Analyst role |
| Pipelines / ETL / warehouse | `build-data-pipeline` | Data Engineer role; analysis-only → `analyze-data` |
| UX flows and specs | `design-ux-flow` | UI/UX Designer |
| Visual / IA critique (no code) | `design-review` | UI/UX or Reviewer |
| a11y conformance | `accessibility-review` | QA + Frontend |
| Generic CI/CD deploy | `setup-deployment` | DevOps Engineer |
| System topology & capacity | `system-design` | System Engineer |
| Cloudflare Workers/Pages | `wrangler` | Cloudflare Engineer |
| Stateful AI agents, workflows, or fibers | `agents-sdk` | Cloudflare Engineer |
| MCP server configuration | `configure-mcp` | Cloudflare Engineer |
| Agentic commerce flows | `configure-agent-commerce` | Backend Developer |
| Vietnam accounting controls, reconciliations, or close evidence | `manage-vietnam-accounting` | Vietnam Accounting Specialist; tax position/legal interpretation -> qualified human reviewer |
| Vietnam legal compliance, contract vetting, or Decree 13 DPIA | `manage-vietnam-legal` | Vietnam Legal Counsel role; litigation/court representation -> qualified human legal counsel |
| Vietnam AI Law 134/2025 compliance audit, risk classification, or conformity assessment | `audit-ai-compliance` | Vietnam Legal Counsel role; regulatory filings -> qualified human legal counsel |
| Vietnam formal legal opinion drafting, statutory analysis, or non-litigation caveats | `draft-legal-opinion` | Vietnam Legal Counsel role; external representation/issuance -> qualified human legal counsel |
| Agent-ready web discovery | `configure-agent-headers` + `manage-api-catalog` | Agent Discovery Engineer |
| Root-cause analysis & defect reproduction | `systematic-debugging` | QA Engineer |
| Combinatorial test matrix reduction | `combinatorial-testing` | QA Engineer |
| Formal 6-property checking & hash-tracked verification ledger | `verify-formal-properties` | SDET role; distributed concurrency -> TLA+ / Alloy |
| Authoring, refactoring, or auditing SKILL.md bundles | `author-agent-skills` | Agent Coordinator role |
| Modern auth, OAuth2 PKCE, session revocation, or tenant isolation | `implement-auth` | Backend Developer |
| PostgreSQL query optimization, connection pooling, or RLS policies | `optimize-postgres` | Backend Developer |
| Advanced component composition, slot delegation, headless decomposition | `component-composition` | Frontend Developer |
| Native CSS View Transitions, shared element morphing, route transitions | `implement-view-transitions` | Frontend Developer |
| React Native / Expo New Architecture, Hermes, FlashList recycling, offline sync | `develop-mobile-app` | Mobile Engineer |
| Mobile EAS Build, signing credentials, OTA updates, App Store compliance | `deploy-mobile-app` | Mobile Engineer |
| Direct-response copywriting, conversion copy, behavioral psychology | `write-copy` | Content Writer |
| Content strategy, pillar-cluster taxonomy, funnel mapping, decay triage | `design-content-strategy` | Content Manager |
| Technical SEO audit, crawl budgets, AI bot governance | `audit-technical-seo` | SEO Analyst role |
| Connected Schema.org @graph JSON-LD, E-E-A-T credentials | `implement-schema-markup` | SEO Analyst role |
| Enterprise MCP server architecture, tool contract design, stateless HTTP transport | `architect-mcp-server` | Technical Architect |
| Recursive system & task decomposition, DAG dependencies, disk-backed persistent planning | `decompose-agentic-system` | Technical Architect |
| Columnar database architecture, sparse indexing, ClickHouse / DuckDB tuning | `optimize-olap-database` | Data Engineer role |
| In-process embedded analytical SQL (chDB, DuckDB), cross-source joins | `query-analytical-engine` | Data Analyst role |
| Controlled chaos engineering, steady-state verification, game day drills | `orchestrate-chaos-experiment` | SRE role |
| High-throughput LLM serving, vLLM v1 PagedAttention, DRA GPU scheduling | `deploy-vllm-inference` | AI Systems Engineer role |
| Concentric border radius, OKLCH lightness delta steps, APCA contrast math | `design-system-engineering` | UI/UX Designer role |
| 100% state coverage & optical finish gate criteria | `anti-ui-slop-finish-gate` | UI/UX Designer role |
| 2px optical button padding offsets, play centroid shift, iOS zoom guard | `frontend-micro-polish` | Frontend Developer role |
| URL search param switchers (?__state=, ?__variant=) for component previews | `interactive-component-workbench` | Frontend Developer role |
| 6-axis hostile scenario resilience testing (break-axes) | `hostile-component-stress-testing` | QA Engineer role |
| Tripartite evidence triage (screenshot + DOM snapshot + console/telemetry) | `playwright-evidence-qa` | QA Engineer role |
| Zero-execution static AST security analysis for third-party skills | `skill-preflight-ast-check` | Security Engineer role |
| Token budget allocation, semantic deduplication, lost-in-the-middle ordering | `context-optimization` | Prompt Engineer role |
| Benchmark suites, rubric scoring, failure taxonomies, release gates | `agent-evaluation` | SDET role |
| Bounded tool execution, structural delimiter isolation, canary tokens | `prompt-injection-defense` | Security Engineer role |
| Machine-readable DESIGN.md frontmatter tokens, concentric radii, tabular-nums | `design-md-specification` | UI/UX Designer role |
| 60fps/120fps hardware acceleration, composite-only transforms, spring physics | `motion-performance-engineering` | Frontend Developer role |
| Core Web Vitals thresholds (LCP, INP, CLS), LoAF profiling, Lighthouse CI | `web-quality-audit` | QA Engineer role |
| Redis Lua fencing tokens, cache-stampede protection, hot-key sharding | `design-caching-and-locking` | Backend Developer role |
| Safe monolith extraction, Strangler Fig seams, characterization tests | `refactor-legacy-code` | Backend / Frontend Developer |
| SHA-pinned GitHub Actions, OIDC auth, SLSA CI/CD hardening | `configure-ci-cd-pipeline` | DevOps Engineer role |
| SVPG 4-risk continuous discovery, OST, model interviewing, assumption scoring | `conduct-product-discovery` | Product Manager role |
| DEEP backlog ordering, Sprint Goal, DoR/DoD, SPIDR slicing, Evals Triad sign-off | `manage-product-backlog` | Product Owner role |
| Kahn DAG cycle checks, CPM float, Monte Carlo P85 forecast, Token FinOps caps | `manage-project-delivery` | Project Manager role |
| STRIDE + CSA MAESTRO 7-layer threat modeling, MCP01-10 audit, PQC CBOM | `threat-model-system` | Security Engineer role |
| Adversarial AI red teaming, Attack Success Rate gates, EU AI Act Art 15 | `red-team-ai-system` | Security Engineer role |
| NIST CSF GV.RR containment, CVSS4xEPSSxKEV triage, EU CRA 24h SLA | `respond-security-incident` | Security Engineer role |
| Sparrow SAST / On-Demand MOIS 49/KISA, OWASP, MISRA audit readiness & SARIF waivers | `prepare-sparrow-sast-audit` | Security Engineer role |

## Backlog (not yet skills)

### Priority 2

- `3d-material-pipeline` (not yet created)

### Priority 3

- `frontend-state-management` (not yet created)

## Naming Rules

- prefer generic names over stack-specific names
- categorize skills under their respective taxonomy folders (agent, foundation, backend, frontend, platform, security-data, documentation, education)
- move stack-specific or org-specific variants into overlays when they are not portable

## Skill Authoring Standard

Every `SKILL.md` is an [Agent Skills](https://agentskills.io/specification) manifest (the open standard indexed by skills.sh) layered with this pack's progressive-disclosure, budget, and governance validators (`validate-skills.py`, `validate-skill-sections.py`, `validate-skill-security.py`, `validate-routing-collisions.py`).

### Required Frontmatter

1. `name`: lowercase letters, numbers, and hyphens only (`^[a-z0-9-]{1,64}$`), matching the skill directory name, no XML tags or reserved words.
2. `description`: third-person, single-line, strictly `<= 160` characters (`MAX_DESCRIPTION_CHARS`) to avoid largest-first eviction under Antigravity's `20,000`-token shared customization budget. Must include a `"Use when "` clause; append a concise negative trigger (`; not <lookalike>`) for sibling skills.
3. `version`: SemVer `X.Y.Z` (optionally with prerelease tag, e.g., `1.0.0`, `2.0.0`), enforced by `validate-skills.py`.
4. `allowed-tools`: non-empty list of lowercase/underscore tool names validated against `core/policies/mcp-tool-map.yaml` and the owning role's denied actions in `core/policies/action-boundaries.yaml`.

Optional spec fields (`license`, `compatibility`, `metadata`) may be added when they carry real information (`metadata` must map string keys to string values).

### Required Body Sections

1. H1 title matching the skill name in title case (must not end with `Skill`).
2. One short `"Use this skill..."` intro paragraph.
3. Baseline sections (`validate-skills.py`): `## Core Rules`, `## Suggested Process`, `## Checklist` (`>= 5` actionable `- [ ]` items), and `## Related Skills` (`- **skill-name**: description`).
4. Governance sections (`validate-skill-sections.py`): `## Output Contracts` (canonical heading — do not use `## Output Schema` or `## Output Artifact Guidance`), `## Failure Modes`, `## Security Guardrails`, `## Common Rationalizations`, and `## Red Flags` (must not duplicate a rationalization table inside `## Red Flags`).
5. Recommended section for new/refactored skills (`author-agent-skills` / `audit_skill_readiness.py`): `## When to Use`.

Keep core skills repo-agnostic by default; put stack-specific or org-specific assumptions in adapters or overlays.

### References Subdirectory Policy

Use one-level-deep `references/`, `examples/`, and `scripts/` subdirectories for Tier-3 on-demand detail:

- long external-spec excerpts (e.g., `agent-a2a-protocol/references/a2a-spec.md`)
- framework or stack variant guides (e.g., `turnstile-spin/references/{astro,hugo,nextjs-app,nextjs-pages,sveltekit,vanilla-html}.md`)
- deep rules/checklists summarized by `SKILL.md` (e.g., `durable-objects/references/{rules,testing,workers}.md`)
- deterministic pure-stdlib helper scripts exposing `--help` and `--self-test`

Rules enforced by validators:

- keep `references/` strictly **one level deep** (nested subdirectories fail `validate-skills.py`)
- every file under `references/`, `examples/`, and `scripts/` must be referenced by relative path or filename inside `SKILL.md` (orphan companions fail `validate-skill-sections.py`)
- do not duplicate content between `SKILL.md` and `references/`; link each reference with a short hint of when to read it
- keep companion Python scripts free of dynamic execution (`eval`/`exec`/`compile`) and Lethal Trifecta combinations (`validate-skill-security.py` scans both `core/skills/` and `overlays/*/skills/`)

### Size & Budget Guidance

- `SKILL.md` must stay strictly `< 200` lines and `< 20,000` bytes (`MAX_SKILL_BYTES`, under Antigravity's `24,000`-byte preloaded limit and Claude Code's `20,000`-char re-attachment cap).
- Aim for `80`–`180` lines; move deep tables, manifests, and examples into `references/` or `examples/`.
- Aggregate skill discovery footprint must stay `<= 16,000` tokens (`ANTIGRAVITY_SKILLS_BUDGET_TOKENS`, preserving headroom inside Antigravity's `20,000`-token shared customization budget).

### Domain Cluster Notes (2026)

- The **MMO cluster** spans multiple taxonomies by design (foundation for content/ROI, platform for infra/automation, security-data for assets/tracking). Their pre-2025.4 drift has been retired; current skills carry Legal & Compliance Notices that map to `REVIEW-SYSTEM LOCK` in the `mmo-engineer` role.
- The **R3F/3D cluster** migrated from `core/skills/frontend/` to `overlays/r3f-stack/skills/` in v4.0.0. The `3d-graphics-engineer` role toolbox resolves via overlay. See `overlays/r3f-stack/README.md` for the migration notes.

## Validation Gate

Run these checks before treating skill changes as complete:

```bash
python -B core/scripts/validate-skills.py
python -B core/scripts/validate-skill-sections.py
python -B core/scripts/validate-skill-security.py
python -B core/scripts/validate-routing-collisions.py
python -B core/scripts/validate-all.py --parallel
```

The validators enforce:

- frontmatter `name`, `description` (`<= 160` chars, `"Use when "`), SemVer `version`, `allowed-tools` policy alignment, and aggregate `<= 16,000`-token customization budget
- Agent Skills spec compliance: hyphen placement, no XML tags, no reserved words, H1 matches skill name
- `< 200`-line and `< 20,000`-byte body caps plus flat 1-level `references/` and zero orphan companion files
- baseline and governance sections (`Output Contracts`, `Failure Modes`, `Security Guardrails`, `Common Rationalizations`, non-duplicated `Red Flags`)
- static AST safety (OWASP AST01–AST10 / Lethal Trifecta) across all `core/skills/` and `overlays/*/skills/`
- pairwise description TF-IDF cosine `< 0.72` and `tune`/`holdout` Top-3 recall `>= 0.85`
- valid `Related Skills`, role toolbox ownership, and workflow step references

Skill changes are not done until all checks pass.

Last updated: 2026-12-30
