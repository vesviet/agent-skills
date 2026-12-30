# Harness Card — `@vesviet/agent-skills` (`6.3.3`)

> **Framework**: **CAR (Control · Agency · Runtime)** × **38 HARNESS-DB Dimensions (`D1`–`D38`)**
> **Catalog**: **40** Roles · **200** Skills (`186` Core + `14` Overlays) · **29** Workflows · **63** JSON Schema Contracts · **17** Team Packs · **21** Overlays · **23** Core Validators
> **Evidence Policy**: Every `path/file.ext:line` locator below resolves directly to a verified non-blank line in this repository, and every metric comes from local deterministic test/validator execution.

---

## 1. CAR Architecture Summary

| CAR Axis | Architectural Responsibility | Core Primitives & Wave 3 Enforcement |
|---|---|---|
| **Control** | Deterministic rules, fail-closed policy boundaries, externalized contracts, scoped skill subsets, and static/CI invariants | `core/rules/code.md:9`, `core/policies/action-boundaries.yaml:1903`, `core/policies/data-classification.yaml:19`, `core/contracts/task-contract.schema.json:7`, `core/scripts/task-contract.py:88`, `core/scripts/profile-scope.py:429`, `core/scripts/deterministify.py:19`, `core/scripts/validate-all.py:26` |
| **Agency** | Bounded role toolboxes, HITL approval escalations, A2A 1.0 contracts, AST skill-safety vetting, anti-poisoning memory lineage, and context compaction | `core/roles/role-standard.md:16`, `core/scripts/validate-policies.py:48`, `core/scripts/validate-skill-security.py:149`, `core/scripts/manage-memory-vault.py:186`, `core/scripts/compact-context.py:21`, `adapters/antigravity/ANTIGRAVITY.md:30` |
| **Runtime** | Pre/post-tool policy gates, spend & circuit-breaker rails, stop-time evidence verification, sandboxed command execution, OTel GenAI trace replay, commit diff auditing, and multi-platform CLI delivery | `core/scripts/hooks/session-start.py:35`, `core/scripts/hooks/check-policy.py:1044`, `core/scripts/hooks/log-trace-span.py:160`, `core/scripts/hooks/suggest-compact.py:110`, `core/scripts/hooks/finish-gate.py:544`, `core/scripts/audit-git-diff.py:643`, `core/scripts/replay-trace-gate.py:542`, `core/scripts/eval-skill-lift.py:325`, `core/scripts/sandbox-exec.py:174`, `bin/agent-skills.mjs:20` |

---

## 2. CAR Axis Breakdown

### Control — Rules, Policies, Contracts, Scoping & Determinism
- **Always-On Rule Hierarchy & Verification Gate**: `core/rules/code.md:9` enforces rule-check preflight, `core/rules/code.md:13` binds Policy-as-Code (`action-boundaries.yaml` + `data-classification.yaml`), and `core/rules/code.md:15` mandates local test/lint/build verification before completion claims.
- **Externalized TaskContract & Scope Freeze**: `core/contracts/task-contract.schema.json:7` (`additionalProperties: false`) and `core/scripts/task-contract.py:88` externalize `goal`, `owns`, `forbidden_paths`, `required_checks`, `acceptance_criteria`, and `budgets` into `.agent/task-contract.json` outside chat context.
- **Per-Repo Profile Scoping**: `core/policies/harness-presets.json:3` and `core/scripts/profile-scope.py:429` define 9 task-first presets (`review`, `security-audit`, `debug`, `backend-api`, `frontend-ui`, `architect`, `full`, `core-10`, `frontier-minimal`) and `.agent-skills.yaml` scoping (`_parse_yaml_minimal` at `core/scripts/profile-scope.py:201`), cutting active skill surface by **91.0%–97.5%**.
- **Deterministify Pipeline**: `core/scripts/deterministify.py:19` converts recurring prose constraints/corrections into AST-checked (`core/scripts/deterministify.py:1551`) deterministic `pytest` tests and validators while preserving the `29` workflows / `23` validators / `63` schema pins ([`docs/deterministify.md`](docs/deterministify.md)).

### Agency — Bounded Toolboxes, A2A Contracts, Memory Lineage & Skill Safety
- **Skill Toolbox Lock & Least-Agency**: `core/roles/role-standard.md:16` locks each of the **40** roles to Primary/Supporting skills; `core/scripts/validate-policies.py:48` enforces `NEVER_ALLOWED` and `ALWAYS_DENIED` (`bypass_ai_guardrail`) across all **40** profiles.
- **OWASP ASI01–10 & AST01–10 Governance**: `core/roles/role-standard.md:27` and `core/roles/role-standard.md:41` codify agentic & skill security tiers; `core/scripts/validate-skill-security.py:149` detects Lethal Trifecta combinations (`D_priv AND C_untrusted AND E_net AND NOT S_box`) across all **200** skills (`186` core + `14` overlay).
- **Memory Vault Lineage & Anti-Poisoning**: `core/scripts/manage-memory-vault.py:186` validates `source_refs` (`path#lines@commit`) against traversal/injection, and `core/scripts/manage-memory-vault.py:788` (`doctor --check-staleness`) audits `valid_until` expiry and git line-range drift.
- **Context Compaction & Two-Tier JIT Discovery**: `adapters/antigravity/ANTIGRAVITY.md:30` keeps startup metadata `< 5 KB` with SHA-256 verification; `core/scripts/compact-context.py:21` and `core/scripts/hooks/suggest-compact.py:110` manage 20/80 Head-Tail truncation and phase-boundary compaction advisories.

### Runtime — Hooks, Spend Rails, Sandbox, Replay, Diff Audit & CLI
- **Runtime Hooks Wiring**: `.cursor/hooks.json:4` and `adapters/claude/settings.template.json:5` wire `SessionStart` (`core/scripts/hooks/session-start.py:35`), `PreToolUse` (`core/scripts/hooks/check-policy.py`), `PostToolUse` (`core/scripts/hooks/log-trace-span.py:160`), and `Stop` (`core/scripts/hooks/finish-gate.py:544`).
- **Spend Rails & Circuit Breaker**: `core/scripts/hooks/check-policy.py:1044` enforces `max_tool_calls`, `max_tokens`, `max_cost_usd`, `max_consecutive_failures`, and `max_missing_progress_steps` from active OTel spans (exit `1` deny / exit `2` HITL escalation), plus protected-config guards (`core/scripts/hooks/check-policy.py:504`) and git-hook bypass detection (`core/scripts/hooks/check-policy.py:580`).
- **Stop-Time Finish Gate**: `core/scripts/hooks/finish-gate.py:544` cross-checks git working-tree modifications against TaskContract `owns`/`forbidden_paths` and verifies post-edit verification spans (`core/scripts/hooks/finish-gate.py:29`) with `exit_code == 0`, preserving pass-through compatibility when no contract or trace exists.
- **Commit-Time Diff Auditor & Replay/Eval Gates**: `core/scripts/audit-git-diff.py:643` detects out-of-scope edits, blind edits without prior read spans, prompt-injection/secret markers, and emits optional HMAC-SHA256 chained OCSF 99001 logs (`core/scripts/audit-git-diff.py:466`) via [`adapters/git/pre-commit.template`](adapters/git/pre-commit.template) (`adapters/git/pre-commit.template:33`) without touching `.git/hooks/`. `core/scripts/replay-trace-gate.py:542` and `core/scripts/eval-skill-lift.py:325` verify golden traces and paired `no-skill` vs `with-skill` lift.
- **Execution Isolation & Cross-Platform CLI**: `core/scripts/sandbox-exec.py:174` enforces tokenized argv (no `shell=True`), mount/env isolation, and Docker/container hardening; `bin/agent-skills.mjs:20` installs scoped presets across `antigravity`, `claude`, `cursor`, `codex`, `zcode`, and `generic` (`README.md:22`, `docs/agent-install.md:25`).

---

## 3. HARNESS-DB 38-Dimension Matrix (`D1`–`D38`)

| Dim | Dimension Name | CAR Axis | Mechanism in `agent-skills` | Verified Locator | Enforcement / Measured Proof |
|---|---|---|---|---|---|
| D1 | Always-On Rule Hierarchy | Control | Global rules + META-RULE preflight before commands | `core/rules/code.md:9` | `validate-rules.py` exit `0` |
| D2 | Policy-as-Code Action Boundaries | Control | 40-role permission tiers & fail-closed default `requires_approval` | `core/policies/action-boundaries.yaml:80` | `validate-policies.py --strict` (`40/40`) |
| D3 | Irreversible Action & Human Oversight Gate | Control | `NEVER_ALLOWED` / `ALWAYS_DENIED` verbs gated to approval/deny | `core/scripts/validate-policies.py:48` | `validate-policies.py --strict` (`0` errors) |
| D4 | Data Classification & Sensitivity Tiers | Control | 5-tier data handling (`untrusted`..`restricted`) | `core/policies/data-classification.yaml:19` | `validate-policy-consistency.py` exit `0` |
| D5 | Externalized TaskContract Schema | Control | Strict Draft 2020-12 contract (`additionalProperties: false`) | `core/contracts/task-contract.schema.json:7` | `task-contract.py --self-test` pass |
| D6 | TaskContract Path Ownership & Precedence | Control | `--contract > AGENT_TASK_CONTRACT_PATH > .agent/task-contract.json` | `core/scripts/task-contract.py:88` | `task-contract.py --self-test` pass |
| D7 | Per-Repo Profile & Preset Scoping | Control | 9 named presets + `.agent-skills.yaml` scope resolution | `core/scripts/profile-scope.py:429` | `profile-scope.py --self-test` (`91.0%–97.5%` cut) |
| D8 | Zero-Dependency YAML Config Parity | Control | Pure-stdlib & pure-JS `.agent-skills.yaml` parser parity | `core/scripts/profile-scope.py:201` | `profile-scope.py` + `cli.test.mjs` (`22/22`) |
| D9 | Deterministify Rule Synthesis | Control | Converts recurring corrections/docs into 4 deterministic rule kinds | `core/scripts/deterministify.py:19` | `deterministify.py --self-test` pass |
| D10 | AST Safety Verification of Generated Checks | Control | AST walker blocks `eval`/`exec`/`compile`/`shell=True` | `core/scripts/deterministify.py:1551` | `deterministify.py --self-test` pass |
| D11 | Master Pack Validation Gate | Control | 23-validator suite with text/JSON/SARIF output | `core/scripts/validate-all.py:26` | `validate-all.py --parallel` (`23/23` pass) |
| D12 | Version & Catalog Pin Synchronization | Control | Cross-file `6.3.3` and live count pins (`40/200/29/63/23`) | `core/scripts/validate-version-sync.py:56` | `validate-version-sync.py` + `check-npm-version-sync.mjs` |
| D13 | Index & Registry Completeness | Control | Verifies every skill/role/workflow/overlay/pack is indexed | `core/scripts/validate-indexes.py:41` | `validate-indexes.py` exit `0` |
| D14 | Role Skill-Toolbox Lock | Agency | Restricts execution to Primary/Supporting role skills | `core/roles/role-standard.md:16` | `validate-skill-ownership.py` exit `0` |
| D15 | OWASP ASI01–10 Agentic Threat Model | Agency | Role-standard baseline across goal hijack to rogue agents | `core/roles/role-standard.md:27` | `validate-2026-compliance.py` exit `0` |
| D16 | OWASP AST01–10 Skill Supply-Chain Controls | Agency | Skill provenance, isolation, and anti-tampering posture | `core/roles/role-standard.md:41` | `validate-skill-security.py` (`0` violations) |
| D17 | Lethal Trifecta AST Scanner | Agency | Detects `D_priv AND C_untrusted AND E_net AND NOT S_box` | `core/scripts/validate-skill-security.py:149` | `200/200` skills clean (`186` core + `14` overlay, `0` lethal) |
| D18 | Skill Trigger Routing Collision Audit | Agency | TF-IDF cosine `< 0.72` & Top-3 trigger recall `>= 0.85` | `core/scripts/validate-routing-collisions.py:125` | Max cosine `0.5237`, `1.0` Top-3 recall |
| D19 | Two-Tier JIT Skill Discovery | Agency | `< 5 KB` Tier-1 metadata index + SHA-256 Tier-2 verification | `adapters/antigravity/ANTIGRAVITY.md:30` | `validate-discovery-manifests.py` exit `0` |
| D20 | Memory Vault Source Lineage | Agency | Validated `source_refs` (`path#lines@commit`) against traversal | `core/scripts/manage-memory-vault.py:186` | `manage-memory-vault.py --self-test` pass |
| D21 | Memory Vault Staleness & Anti-Poisoning Doctor | Agency | Audits `valid_until`, line bounds, and git diff staleness | `core/scripts/manage-memory-vault.py:788` | `manage-memory-vault.py --self-test` pass |
| D22 | Context Compaction & 20/80 Head-Tail Guard | Agency | 10-slot working state + secret scrubbing on spillover | `core/scripts/compact-context.py:21` | `validate-contracts.py` exit `0` |
| D23 | Behavioral Pressure & Refusal Testing | Agency | 42 pressure scenarios across 23 roles and 6 pressure axes | `core/scripts/run-pressure-evals.py:137` | `run-pressure-evals.py --self-test` (`42/42`) |
| D24 | Verification-Before-Completion Protocol | Agency | Mandates fresh local test/lint/build evidence before "done" | `core/rules/code.md:15` | Enforced by `finish-gate.py` & `validate-rules.py` |
| D25 | Session Bootstrap & Post-Compaction Anchor | Runtime | `< 2500`-byte startup/clear/compact protocol re-anchor | `core/scripts/hooks/session-start.py:35` | Wired in `.cursor/hooks.json` & Claude template |
| D26 | Strategic Compaction Threshold Advisory | Runtime | Tracks tool-call cadence & recommends phase compaction | `core/scripts/hooks/suggest-compact.py:110` | Non-blocking exit `0` on `preToolUse` |
| D27 | MCP Tool-to-Action Classification | Runtime | Regex prefix & pattern mapping for MCP tool risk routing | `core/policies/mcp-tool-map.yaml:10` | `validate-policies.py --strict` exit `0` |
| D28 | Protected Config Tamper Guard | Runtime | Blocks mutating protected policy/hook/rule basenames | `core/scripts/hooks/check-policy.py:504` | `check-policy.py --self-test` pass |
| D29 | Git Hook Bypass Prevention | Runtime | Blocks `--no-verify`, `--hooks-path`, clustered `-n` flags | `core/scripts/hooks/check-policy.py:580` | `check-policy.py --self-test` pass |
| D30 | Spend Rails & Failure Circuit Breaker | Runtime | Enforces `max_tool_calls`, tokens/USD, consecutive failures | `core/scripts/hooks/check-policy.py:1044` | Exit `1` deny / exit `2` HITL escalation |
| D31 | Stop-Time Finish Gate & Evidence Freshness | Runtime | Checks git edits vs `owns` + post-edit verify `exit_code == 0` | `core/scripts/hooks/finish-gate.py:544` | `finish-gate.py --self-test` pass |
| D32 | OTel GenAI Span Telemetry & Cost Accounting | Runtime | Emits schema-validated JSONL spans with token/USD costs | `core/scripts/hooks/log-trace-span.py:160` | `log-trace-span.py --self-test` pass |
| D33 | OCSF 99001 Audit Trail & HMAC Chaining | Runtime | Emits OCSF 99001 events + HMAC-SHA256 chained diff logs | `core/scripts/audit-git-diff.py:466` | `audit-git-diff.py --self-test` pass |
| D34 | Commit-Time Zero-Token Diff Auditor | Runtime | Flags `owns` violations, blind edits, injections, `.env` leaks | `core/scripts/audit-git-diff.py:643` | Opt-in via `adapters/git/pre-commit.template:33` |
| D35 | CI Trace-Replay Regression Gate | Runtime | Validates golden-trace schema, causal ordering & budgets | `core/scripts/replay-trace-gate.py:542` | Golden trace (`6` spans, `$0.133`, `0` errors) |
| D36 | Paired Skill-Lift Evaluation Harness | Runtime | Paired `no-skill` vs `with-skill` exact sign test & Wilson CI | `core/scripts/eval-skill-lift.py:325` | `eval-skill-lift.py --self-test` pass |
| D37 | Container & Tokenized Command Sandbox | Runtime | Rejects `shell=True`/metacharacters, isolates mounts/env | `core/scripts/sandbox-exec.py:174` | `sandbox-exec.py --self-test` (`5/5` ASI05) |
| D38 | Cross-Platform Hook & CLI Delivery | Runtime | Cursor/Claude/Codex adapters + 6-target CLI installer | `bin/agent-skills.mjs:20` | `tests/npm/cli.test.mjs tests/npm/cli-utils.test.mjs` (`25/25` pass; `1211` pack files) |

---

## 4. Cross-Platform Adapter & Telemetry Surfaces

- **Cursor Hooks** (`.cursor/hooks.json:4`): `sessionStart`, `beforeReadFile`, `preToolUse` (`check-policy.py` + `suggest-compact.py`), `beforeShellExecution`, `beforeMCPExecution`, `afterFileEdit`, `beforeSubmitPrompt`, `postToolUse`, `stop` (`finish-gate.py` + `log-trace-span.py`), `sessionEnd`.
- **Claude Code Settings** (`adapters/claude/settings.template.json:5`): `SessionStart`, `PreToolUse`, `PostToolUse`, `Stop` (`finish-gate.py --format json`) plus allow/deny command permissions.
- **OpenAI Codex Template** (`core/codex/config.template.toml:7`): `AGENTS.md` instructions, `approval_policy = "ask"`, `sandbox = "workspace"`, `[a2a]` discovery.
- **Session Forensics CLI** (`core/scripts/diagnose-session.py:2`): 7-dimension forensic analyzer (`skill_timeline`, `plan_adherence`, `repeated_work`, `stumbles`, `quality_evidence`, `request_conflicts`, `cost_and_time`).
- **CLI Preset & Target Parity** (`bin/agent-skills.mjs:618`, `package.json:4`): Synchronized `6.3.3` package (`VERSION:1`, `package.json:3`), 6 install targets (`antigravity`, `claude`, `cursor`, `codex`, `zcode`, `generic`), `--preset`, `--presets` / `--list-presets`, and `--config` / `.agent-skills.yaml`.

---

## 5. Locally Measured Proof (`6.3.3`)

All checks below were executed directly in the repository root:

| Check / Command | Measured Result | Scope / Key Output |
|---|---|---|
| `python core/scripts/validate-all.py --parallel --format json` | **PASS** (`exit 0`) | `total: 23`, `failed: 0` across `40` roles, `200` skills (`186` core + `14` overlay), `29` workflows, `63` schemas, `17` packs, `21` overlays |
| `python core/scripts/validate-policies.py --strict --format json` | **PASS** (`exit 0`) | `role_profiles_checked: 40`, `error_count: 0` |
| `python core/scripts/validate-routing-collisions.py` | **PASS** (`exit 0`) | `200` skills checked; max pairwise cosine `0.5237 < 0.72`; `tune Top-3 = 1.0`, `holdout Top-3 = 1.0` |
| `python core/scripts/validate-skill-security.py` | **PASS** (`exit 0`) | `200` skills scanned (`186` core + `14` overlay), `0` violations, `0` lethal trifecta |
| `python core/scripts/validate-golden-evals.py` & `run-pressure-evals.py --self-test` | **PASS** (`exit 0`) | `17` golden assets (`178` case pairs) + `42` pressure scenarios (`23` roles, `6` axes) |
| `python core/scripts/profile-scope.py --list-presets --json` | **PASS** (`exit 0`) | `9` presets: `review` (`8/200`, `-96.0%`), `security-audit` (`12/200`, `-94.0%`), `debug` (`10/200`, `-95.0%`), `backend-api` (`15/200`, `-92.5%`), `frontend-ui` (`18/200`, `-91.0%`), `architect` (`14/200`, `-93.0%`), `full` (`200/200`, `0.0%`), `core-10` (`10/200`, `-95.0%`), `frontier-minimal` (`5/200`, `-97.5%`) |
| `python core/scripts/replay-trace-gate.py --format json` | **PASS** (`exit 0`) | `traces_checked: 1`, `failed_traces: 0`, `6` spans, `3` tool calls, `23,160` tokens, `$0.133`, `0` error spans |
| Core & `v6.3.x` `--self-test` scripts (`19/19`) | **PASS** (`exit 0`) | 11 Wave 3 scripts (`finish-gate.py`, `task-contract.py`, `check-policy.py`, `log-trace-span.py`, `audit-git-diff.py`, `replay-trace-gate.py`, `eval-skill-lift.py`, `profile-scope.py`, `manage-memory-vault.py`, `deterministify.py`, `sandbox-exec.py`) + 8 harness & security checks (`diagnose-session.py`, `build-pr-evidence.py`, `compress-tool-output.py`, `bench-policy-guard.py`, `evolve-harness.py`, `rig-runner.py`, `audit-doc-drift.py`, `wrap_untrusted_source.py`) |
| `node scripts/check-npm-version-sync.mjs` & `node --test tests/npm/cli.test.mjs tests/npm/cli-utils.test.mjs` | **PASS** (`exit 0`) | Version sync `6.3.3`, `25 / 25` npm CLI tests pass, `1211` packaged files in `npm pack --dry-run` |

Related documentation: [`README.md`](README.md) · [`docs/agent-install.md`](docs/agent-install.md) · [`docs/git-diff-auditor.md`](docs/git-diff-auditor.md) · [`docs/deterministify.md`](docs/deterministify.md) · [`docs/github-metadata.md`](docs/github-metadata.md)
