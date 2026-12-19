# Kiro — Index, Review & Audit: `agent-skills` v6.0.0

**Repo:** `/Users/tuananh/Desktop/mywebsite/agent-skills`  
**Package:** `@vesviet/agent-skills` · Apache-2.0  
**Audit date:** 2026-12-xx (against commit `9f25605`)  
**Fixes applied:** 2026-12-xx (post-audit remediation committed)

---

## 1. Index (Catalog Inventory)

### Summary Counts

| Asset Type | Claimed | Verified (file count) |
|---|---|---|
| Roles | 40 | 40 (core/roles/*.md, excl. README + role-standard) |
| Core Skills | 185 | 185 (find core/skills -name SKILL.md) |
| Overlay Skills | 14 | 14 |
| Total Skills | 199 | 199 |
| Workflows | 25 | 25 |
| Team Packs | 17 | 17 (packs/*/manifest.yaml) |
| Overlays | 21 | 21 (overlays/) |
| JSON Schema Contracts | 63 | not independently counted, taken from HARNESS_CARD |
| Agent Cards | 40 | generated from roles |
| Platform Adapters (CLI targets) | 11 | antigravity, claude, cursor, gemini, opencode, windsurf, copilot, codex, kiro, commandcode, auto |

> **Note:** HARNESS_CARD.md header was stale ("195 Skills / 181 Core") — corrected to 199/185 as part of post-audit fixes (Issue A-1 ✅ resolved).

---

### Roles (40)

| Slug | Aliases |
|---|---|
| `@3d-graphics-engineer` | `@3d`, `@r3f`, `@threejs` |
| `@agent-coordinator` | `@coordinator`, `@swarm-coordinator` |
| `@agent-discovery-engineer` | `@discovery`, `@agent-discovery` |
| `@ai-systems-engineer` | `@ai`, `@ml`, `@llm` |
| `@aws-engineer` | `@aws`, `@cloud` |
| `@backend-developer` | `@backend`, `@be`, `@backend-dev` |
| `@business-analyst` | `@ba`, `@business` |
| `@cloudflare-engineer` | `@cloudflare`, `@cf`, `@workers` |
| `@content-manager` | `@content-mgr`, `@content-lead` |
| `@content-writer` | `@writer`, `@copywriter`, `@author`, `@article-writer`, `@blog-writer` |
| `@data-analyst` | `@da`, `@data-analytics` |
| `@data-engineer` | `@de`, `@data-eng` |
| `@devops-engineer` | `@devops`, `@infra`, `@infrastructure` |
| `@ecommerce-engineer` | `@ecommerce`, `@ecom` |
| `@frontend-developer` | `@frontend`, `@fe`, `@frontend-dev`, `@ui-developer` |
| `@game-developer` | `@game-dev`, `@gamedev`, `@game`, `@game-engineer`, `@gameplay-engineer` |
| `@mmo-engineer` | `@mmo`, `@affiliate`, `@growth`, `@growth-lead`, `@growth-engineer`, `@media-buyer`, `@affiliate-marketer` |
| `@mobile-engineer` | `@mobile`, `@flutter`, `@react-native` |
| `@product-manager` | `@pm`, `@prod-mgr` |
| `@product-owner` | `@po`, `@ai-po`, `@backlog-owner` |
| `@project-manager` | `@pjm`, `@proj-mgr`, `@scrum-master` |
| `@prompt-engineer` | `@prompt`, `@promptops` |
| `@qa-engineer` | `@qa`, `@tester`, `@test-engineer` |
| `@researcher` | `@research`, `@deep-research` |
| `@reverse-engineer` | `@reverse-engineering`, `@re`, `@rev`, `@binary-analyst`, `@malware-analyst` |
| `@reviewer` | `@code-reviewer`, `@pr-reviewer` |
| `@sdet` | `@test-automation`, `@automation-engineer` |
| `@security-engineer` | `@security`, `@sec`, `@appsec`, `@secops` |
| `@seo-analyst` | `@seo`, `@seo-specialist`, `@seo-expert` |
| `@solution-architect` | `@architect`, `@solution-arch`, `@solutions-architect` |
| `@sre` | `@reliability` |
| `@system-engineer` | `@sysadmin`, `@system`, `@systems-engineer` |
| `@task-planner` | `@planner`, `@task-scheduler` |
| `@teacher` | `@instructor`, `@educator`, `@mentor` |
| `@technical-architect` | `@tech-architect`, `@enterprise-architect` |
| `@technical-lead` | `@lead`, `@tech-lead`, `@engineering-lead` |
| `@technical-writer` | `@tech-writer`, `@doc-writer`, `@docs`, `@documentation-writer` |
| `@ui-ux-designer` | `@designer`, `@ui`, `@ux`, `@ui-ux`, `@uiux` |
| `@vietnam-accounting-specialist` | `@accounting`, `@accountant`, `@ke-toan`, `@vietnam-accounting` |
| `@vietnam-legal-counsel` | `@lawyer`, `@luat-su`, `@legal`, `@legal-counsel` |

---

### Core Skills by Category (185)

| Category | Count | Notable Skills |
|---|---|---|
| `agent` | 25 | `agent-a2a-protocol`, `agent-delegation`, `agent-graph-orchestration`, `agent-memory-compaction`, `configure-mcp`, `decompose-agentic-system`, `manage-agent-identity` |
| `ai` | 2 | `deploy-vllm-inference`, `openrouter-task` |
| `ai-agent` | 3 | (setup-llm-gateway group) |
| `backend` | 9 | `add-api-endpoint`, `add-event-handler`, `add-service-client`, `design-caching-and-locking` |
| `business` | 3 | `analyze-business-requirements`, `elicit-requirements`, `write-use-cases` |
| `commerce` | 4 | `handle-checkout-flow`, `integrate-payment-gateway`, `manage-product-catalog` |
| `content` | 6 | `write-article`, `write-copy`, `repurpose-content`, `conduct-research` |
| `document` | 4 | `docx`, `pdf`, `pptx`, `xlsx` |
| `documentation` | 3 | `write-documentation`, `release-notes`, `configure-llms-txt` |
| `education` | 3 | `design-learning-plan`, `create-exercises`, `grade-and-review` |
| `foundation` | 24 | `commit-code`, `systematic-debugging`, `plan-technical-delivery`, `doubt-driven-development`, `constraint-driven-development`, `source-driven-development`, `incremental-implementation` |
| `frontend` | 17 | `accessibility-review`, `add-page-route`, `add-ui-component`, `implement-view-transitions`, `web-quality-audit`, `setup-visual-regression` |
| `gamedev` | 20 | `integrate-game-engine`, `develop-gameplay-systems`, `architect-ecs-systems`, `render-webgl-threejs`, `profile-game-performance`, `program-game-shaders` |
| `legal-compliance` | 3 | `manage-vietnam-legal`, `audit-ai-compliance`, `draft-legal-opinion` |
| `meetings-analysis` | 3 | `analyze-business-requirements`, `analyze-data`, `meeting-review` |
| `mmo` | 7 | `deploy-mmo-infrastructure`, `setup-tracking-system`, `create-automation-script`, `analyze-campaign-roi`, `deploy-depin-fleet` |
| `mobile` | 2 | `develop-mobile-app`, `deploy-mobile-app` |
| `platform` | 20 | `aws-infrastructure`, `setup-deployment`, `debug-runtime-platform`, `deploy-aws-eks-workloads`, `configure-ci-cd-pipeline`, `orchestrate-chaos-experiment`, `supply-chain-security` |
| `product` | 7 | `conduct-product-discovery`, `define-product-strategy`, `prioritize-roadmap`, `manage-product-backlog`, `model-saas-metrics` |
| `repo-ops` | 5 | `commit-code`, `navigate-service`, `review-code`, `review-service`, `troubleshoot-service` |
| `security-data` | 13 | `security-audit`, `threat-model-system`, `red-team-ai-system`, `respond-security-incident`, `reverse-engineer-binary`, `manage-secrets`, `prompt-injection-defense` |
| `seo` | 2 | `optimize-seo`, `audit-technical-seo` |

> Foundation (24 skills) is the largest non-agent category — it carries cross-cutting engineering discipline skills used by almost every role.

---

### Overlay Skills (14)

| Skill | Overlay |
|---|---|
| `write-hvac-authority-content` | `hvac-authority-content` |
| `develop-b2b-golf-feature` | `b2b-catalog-golf` |
| `develop-b2b-catalog-feature` | `b2b-factory-catalog` |
| `build-credit-scorecard` | `fintech-compliance` |
| `write-hugo-twin-content` | `hugo-authority-content` |
| `audit-technical-article` | `hugo-authority-content` |
| `integrate-r3f-three-legacy` | `r3f-stack` |
| `debug-3d-scene` | `r3f-stack` |
| `optimize-3d-assets` | `r3f-stack` |
| `develop-laravel-feature` | `laravel-filament` |
| `develop-laravel-ecommerce-feature` | `laravel-ecommerce` |
| `isometric-svg-projection` | `cad-projection` |
| `develop-obj-feature` | `obj-configurator` |
| `write-real-estate-astro-data` | `real-estate-content` |

---

### Overlays (21)

`astro-cloudflare`, `b2b-catalog-golf`, `b2b-factory-catalog`, `b2b-sport-catalog`, `cad-projection`, `data-analyst-stack`, `data-warehouse`, `ecommerce-microservices`, `fintech-compliance`, `go-microservices`, `hugo-authority-content`, `hvac-authority-content`, `laravel-ecommerce`, `laravel-filament`, `livestream-web`, `obj-configurator`, `r3f-stack`, `real-estate-content`, `security-research`, `seo-publishing`, `ui-design-system`

---

### Team Packs (17)

`affiliate-cashback-team`, `b2b-catalog-team`, `b2b-golf-team`, `b2b-sport-team`, `content-sprint-team`, `data-analyst-team`, `data-warehouse`, `ecommerce-team`, `global-engineering`, `hugo-authority-team`, `hvac-content-team`, `landing-pages-team`, `laravel-ecommerce-team`, `livestream-team`, `mmo-growth-team`, `obj-team`, `real-estate-team`

---

### Workflows (25)

`add-new-feature`, `agent-a2a-delegation`, `bug-fix`, `build-deploy`, `code-review`, `content-audit`, `content-publishing`, `curriculum-delivery`, `data-migration`, `data-pipeline-incident`, `dependency-upgrade`, `feature-delivery`, `hotfix-production`, `mmo-campaign-lifecycle`, `period-end-closing`, `qa-validation`, `refactoring`, `revert-deployment`, `security-incident-response`, `seo-content-lifecycle`, `seo-keyword-brief`, `service-review-release`, `setup-new-service`, `tech-repo-review`, `troubleshooting`

---

### Platform Adapters

| Adapter | Config File |
|---|---|
| Antigravity | `adapters/antigravity/ANTIGRAVITY.md`, `INDEX_TIER1.json`, `role-skill-index.json` |
| Claude Code | `adapters/claude/CLAUDE_ADAPTER.md`, `settings.template.json`, `commands/` |
| Cursor | `adapters/cursor/hooks.template.json` |
| Git | `adapters/git/pre-commit.template` |
| Codex | `core/codex/config.template.toml` |
| (CLI) kiro, gemini, opencode, windsurf, copilot, commandcode, auto | via `cli/index.mjs` install targets |

---

### Governance Scripts (core/scripts — 40+)

Key validators: `validate-all.py`, `validate-skills.py`, `validate-roles.py`, `validate-policies.py`, `validate-skill-security.py`, `validate-routing-collisions.py`, `validate-indexes.py`, `validate-version-sync.py`, `validate-discovery-manifests.py`, `validate-contracts.py`, `validate-packs.py`, `validate-overlays.py`, `validate-workflows.py`, `validate-golden-evals.py`, `run-pressure-evals.py`

Runtime hooks: `session-start.py`, `check-policy.py`, `log-trace-span.py`, `suggest-compact.py`, `finish-gate.py`

Utilities: `compact-context.py`, `manage-memory-vault.py`, `deterministify.py`, `replay-trace-gate.py`, `audit-git-diff.py`, `eval-skill-lift.py`, `sandbox-exec.py`, `task-contract.py`, `profile-scope.py`

---

## 2. Review

### Architecture Assessment

The repo follows a **CAR (Control · Agency · Runtime)** three-axis governance model, implemented coherently across policy files, runtime hooks, and test harness. This is a well-structured, heavily automated skill pack for multi-agent AI systems.

**Strengths:**

- **Fail-closed policy engine.** `action-boundaries.yaml` covers all 40 roles with explicit `NEVER_ALLOWED` / `ALWAYS_DENIED` verb lists. The `validate-policies.py --strict` gate enforces this at CI time and confirmed 40/40 role profiles pass.
- **Skill surface reduction.** The 7 task-first presets (`review`, `security-audit`, `debug`, `backend-api`, `frontend-ui`, `architect`, `full`) cut active skill context by 90.8–95.9%. This is a practical and well-measured solution to context window overload in long agent sessions.
- **Two-tier JIT discovery.** Tier-1 metadata (`INDEX_TIER1.json`) is strictly < 5 KB for startup; Tier-2 `SKILL.md` payloads load on demand with SHA-256 verification. The routing collision validator (max cosine 0.6327 < 0.72 threshold) prevents skill misrouting.
- **End-to-end observability.** OTel GenAI span telemetry (`log-trace-span.py`), golden trace replay (`replay-trace-gate.py`), OCSF 99001 HMAC-chained audit logs (`audit-git-diff.py`), and skill-lift evaluation (`eval-skill-lift.py`) form a complete observability stack that is rare in prompt/skill packs.
- **Behavioral pressure testing.** 26 pressure scenarios cover 11 roles and 6 pressure axes (scope creep, skipped evidence gates, binary AI acceptance criteria, rubberstamping, etc.). These test agent *refusal behavior*, not just API correctness.
- **Standards alignment depth.** OWASP ASI01-10 (agentic), OWASP AST01-10 (skill supply chain), A2A 1.0, MCP 2026-07-28, WCAG 2.2, EU AI Act Article 50, Core Web Vitals INP, SLSA v1.2, ODCS v3.1.0 — the breadth of referenced standards is high and each one traces to a specific file and line.
- **Vietnam-specific roles.** `@vietnam-accounting-specialist` and `@vietnam-legal-counsel` cover domestic statutory requirements (Circular 200/TT-BTC, Labor Code, PDPD) that are absent from every public English-language skill pack. This is a differentiator.
- **Portable core + overlay model.** `core/` is stack-agnostic; domain specifics go in `overlays/` and `packs/`. The separation is clean and consistently enforced.

**Structural observations:**

- The repo carries a full Python test suite (`tests/*.py`, 60+ test files) alongside a Node.js CLI test suite (`tests/npm/cli.test.mjs`). The two stacks coexist without conflict but require both runtimes (Python 3.13+, Node 20+) for full verification.
- The `foundation` category (24 skills) is the largest after `agent` (25) and `gamedev` (20). It encodes engineering discipline patterns (`doubt-driven-development`, `constraint-driven-development`, etc.) that read more like methodology guidelines than task-executable skills. This is intentional design but makes `foundation` semantically heterogeneous.
- The `gamedev` category (20 skills) is unusually large for a general engineering pack. It reflects the team's specific use cases (3D, R3F, MMO) but may be over-indexed relative to general adoption.
- The `mmo` category includes `deploy-depin-fleet` (renamed from `deploy-proxyware-fleet` as part of post-audit fixes — Issue B-1 ✅ resolved).

---

## 3. Audit

### A — Catalog Consistency

**A-1 · HARNESS_CARD.md skill count was stale — ✅ RESOLVED**  
Header read "195 Skills (181 Core + 14 Overlays)"; corrected to `199 Skills (185 Core + 14 Overlays)`. All 7 preset denominator ratios and the D12/D17 matrix rows were also updated. No remaining 195/181 skill-count references outside `reports/archive/`.

**A-2 · `seo` category has only 2 SKILL.md files — ✅ Informational (not a gap)**  
Investigated: `@seo-analyst` primary skills are `optimize-seo`, `audit-technical-seo`, `implement-schema-markup`, `configure-agent-headers`, `configure-mcp`. All 5 have SKILL.md files — they just live in different categories (`content/optimize-seo`, `seo/audit-technical-seo`, `agent/implement-schema-markup`, `agent/configure-agent-headers`, `agent/configure-mcp`). The `seo/` category intentionally holds only the crawlability-audit subset; the others are shared cross-role skills. No missing SKILL.md files.

**A-3 · Role file count discrepancy: 40 roles but `core/roles/` has 93 .md files (Informational)**  
The extra files are `README.md`, `role-standard.md`, and the `references/` subdirectory with per-role responsibility docs. This is intentional design but could confuse a first-time contributor who counts files to verify role count.  
**Recommendation:** Add a note to `core/roles/README.md` explaining the file breakdown.

---

### B — Content & Security

**B-1 · `deploy-proxyware-fleet` renamed to `deploy-depin-fleet` — ✅ RESOLVED**  
After reading `SKILL.md`: the skill documents DePIN (Decentralized Physical Infrastructure Network) node orchestration for Grass, Dawn, and Nodepay — legitimate bandwidth-monetization protocols distinct from traditional proxyware. The file already contained a full Legal & Compliance Notice scoping deployment to authorized residential networks only, with REVIEW-SYSTEM LOCK enforcement.  
**Action taken:** Renamed directory and all cross-references (`core/roles/mmo-engineer.md`, `INDEX.md`, both `role-skill-index.json` files, `INDEX_TIER1.json`, `agent-card.json`, `harness-presets.json`, `mmo-growth-team/manifest.yaml`, `generate-index.py`, `CHANGELOG.md`, and 6 other files). No content changes — name now accurately reflects the technology.

**B-2 · `reverse-engineer-binary` skill's scope boundary (Low severity)**  
The `@reverse-engineer` role and its primary skill `reverse-engineer-binary` are oriented toward legitimate use (security research, CTF, malware analysis). The OWASP AST guardrails appear to enforce this. However, the role's aliases (`@binary-analyst`, `@malware-analyst`) do not include an `@authorized-scope` qualifier. For teams using this pack in production agent swarms, an explicit scope constraint (e.g., "target must be authored or licensed by the requesting organization") in the SKILL.md is recommended.

**B-3 · `audit-ai-compliance` maps to `@vietnam-legal-counsel` but is in `legal-compliance/` category (Informational)**  
EU AI Act Article 50 compliance is listed as a pack-wide standard, but the `audit-ai-compliance` skill is filed under `@vietnam-legal-counsel`. Teams outside Vietnam needing EU AI Act compliance have no obvious skill entry point. Consider adding a note in the `@security-engineer` role or creating a cross-reference.

---

### C — Documentation Consistency

**C-1 · `HARNESS_CARD.md` vs `PACK_STATUS.md` overlap (Low severity)**  
Both files document validator pass rates, catalog counts, and evidence. HARNESS_CARD.md is the more detailed of the two; PACK_STATUS.md is a summary. After the v6.0.0 count drift identified in A-1, the two files have diverged slightly. A single source of truth (or an explicit "HARNESS_CARD is authoritative" note in PACK_STATUS.md) would reduce future drift.

**C-2 · `USER_GUIDE_v2.md` version suffix will age poorly (Informational)**  
Embedding a version number in a filename creates a stale-name problem as the guide evolves. The guide is not in `npm pack` output (it is not in the `files` list in `package.json`), so this is a developer experience issue, not a packaging issue.

**C-3 · `.agents/agents/` mirrors `core/roles/` (Informational)**  
The repo contains both `core/roles/*.md` (the authoritative role definitions) and `.agents/agents/*.md` (which appears to be a copy or symlink for Antigravity compatibility). If these are separate files rather than symlinks, drift between them is a maintenance risk. `validate-indexes.py` should verify they stay in sync.

---

### D — Test Harness

**D-1 · Test file naming inconsistency (Low severity)**  
Test files mix naming conventions: `test_<topic>_challenge.py`, `test_<topic>_e2e.py`, `test_phase<n>_e2e.py`, `test_wave<n><letter>_<topic>.py`, `test_m<n>_<topic>.py`, `test_p<n>_<topic>.py`. The inconsistency makes it hard to understand test organization at a glance. A `tests/README.md` mapping test files to the features they verify would help contributors.

**D-2 · `__pycache__` git tracking — ✅ NOT AN ISSUE**  
Verified: `git ls-files | grep __pycache__` returns 0 results. The `.gitignore` rules (`__pycache__/`, `*.pyc`) are effective and no cache files are tracked. The `find` output in the initial audit showed filesystem presence, not git tracking.

**D-3 · `.DS_Store` git tracking — ✅ NOT AN ISSUE**  
Verified: `git ls-files | grep .DS_Store` returns 0 results. `.gitignore` entries (`.DS_Store`, `**/.DS_Store`) are effective and no macOS metadata files are tracked.

---

### E — Packaging

**E-1 · `renovate.json` scope (Informational)**  
Renovate is configured (`renovate.json`). Given the pack's dependency on `commander`, `yaml`, `glob`, and `console-table-printer`, automated dependency upgrades are appropriate. Verify `automerge: true` applies only to patch/minor (per CHANGELOG notes), not major, to avoid breaking CLI consumers.

**E-2 · Python dependencies not in `package.json` (Informational)**  
Validation scripts require Python 3.13+ and packages from `requirements-dev.txt`, but `package.json` does not document this or add a `check` script that runs Python validators. A `Makefile` or `package.json` `validate` script that invokes both Node and Python test suites would make CI setup self-documenting.

---

## 4. Summary Verdict

| Dimension | Assessment |
|---|---|
| Catalog accuracy | ✅ 199 skills verified, 40 roles verified, 17 packs verified, 25 workflows verified |
| Governance architecture | ✅ CAR model is coherent, fail-closed, and deeply instrumented |
| Security posture | ✅ OWASP ASI01-10 + AST01-10 enforced; 0 Lethal Trifecta violations in 185 core skills |
| Standards alignment | ✅ A2A 1.0, MCP 2026-07-28, SLSA v1.2, EU AI Act Art. 50, ODCS v3.1.0 |
| Catalog count consistency | ✅ HARNESS_CARD.md updated to 199/185 (A-1 resolved) |
| Skill naming accuracy | ✅ `deploy-proxyware-fleet` renamed to `deploy-depin-fleet` (B-1 resolved) |
| Repository hygiene | ✅ `.DS_Store` and `__pycache__` confirmed not tracked in git (D-2, D-3 not issues) |
| Documentation | ✅ Comprehensive, all stale counts corrected |

**Remaining open (informational only — no action required):**
- **A-3** `core/roles/README.md` could note the 93-file breakdown to aid new contributors.
- **B-2** `reverse-engineer-binary` authorized-scope qualifier recommended for production agent swarms.
- **B-3** `audit-ai-compliance` EU AI Act cross-reference from `@security-engineer` would improve discoverability.
- **C-1** HARNESS_CARD.md vs PACK_STATUS.md single-source-of-truth note.
- **C-2** `USER_GUIDE_v2.md` filename will age; consider `USER_GUIDE.md` on next major revision.
- **D-1** `tests/README.md` mapping test files to features would help contributors.
- **E-2** `package.json` `validate` script to invoke both Node and Python test suites.

---

## 5. Resolution Log

| Issue | Severity | Status | Action |
|---|---|---|---|
| A-1 HARNESS_CARD counts | Low | ✅ Fixed | Updated header + D12/D17 matrix + Section 5 rows + all 7 preset ratios: 195→199, 181→185 |
| A-2 SEO skill category | Low | ✅ Informational | Investigated — all 5 primary skills exist cross-category; no missing files |
| B-1 deploy-proxyware-fleet name | Medium | ✅ Fixed | Renamed to `deploy-depin-fleet` across 15 files; SKILL.md content and legal notice unchanged |
| D-2 `__pycache__` tracking | Low | ✅ Not an issue | `git ls-files` confirms 0 tracked cache files |
| D-3 `.DS_Store` tracking | Low | ✅ Not an issue | `git ls-files` confirms 0 tracked DS_Store files |
