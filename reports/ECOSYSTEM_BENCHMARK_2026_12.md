# GitHub Agent Skills & Harness Engineering Ecosystem Benchmark (2026-12)

> **Snapshot Date:** 2026-12-08 (live `gh api` query across `q=agent-skills` 198,497 repos, `topic:agent-skills` 55,563 repos, `topic:agent-harness` 2,485 repos, `topic:harness-engineering` 1,648 repos).

## 1. Indexed Top Repositories (18 Primary Benchmarks + Ecosystem Index)

| Repository | Stars (2026-12-08) | Category | Signature Mechanism |
| --- | ---: | --- | --- |
| `morluto/rea` | 493,074 | Reverse-Engineering & Evidence Ledger | Deterministic obligation ledgers and evidence correlation |
| `mattpocock/skills` | 342,458 | Lean Modular Skills | Concise TypeScript/engineering slash commands (`spec`, `plan`, `grill-me`) |
| `obra/superpowers` | 334,724 | Agentic Software Workflow | TDD-first disciplined execution loop & subagent-driven development |
| `affaan-m/ECC` | 318,935 | Multi-IDE Harness Pack | Native multi-IDE plugin manifests (`.claude-plugin`, `.cursor-plugin`, `.codex-plugin`, `.antigravity-plugin`, `gemini-extension.json`), telemetry hooks |
| `DietrichGebert/ponytail` | 206,926 | Visual & Ergonomic Dev Harness | Streamlined developer command UX |
| `anthropics/skills` | 205,715 | Canonical Skill Standard | `.claude-plugin/plugin.json` + official skill spec |
| `garrytan/gstack` | 142,876 | Role-Based Virtual Team | Ergonomic phase slash commands + cross-model 2nd-opinion review (`/codex`) |
| `Leonxlnx/taste-skill` | 126,984 | Design Taste & Anti-Slop | Visual aesthetic guardrails preventing generic UI slop |
| `JuliusBrussee/caveman` | 125,517 | Token Compression & Context Profiles | Output compression (`caveman-compress`) & terse/ultra profiles |
| `pbakaus/impeccable` | 123,832 | Design Critique Vocabulary | Actionable critique verbs (`polish`, `bolder`, `critique`, `audit`) |
| `addyosmani/agent-skills` | 123,443 | Core 10+ Lifecycle Skills | Lean minimal default pack (`spec -> plan -> build -> test -> review -> ship`) |
| `paperclipai/paperclip` | 120,359 | Orchestration UI | Task & cost governance |
| `infiniflow/ragflow` | 95,303 | RAG & Knowledge Engine | Deep document parsing & retrieval |
| `lobehub/lobehub` | 86,521 | Agent Platform | Multi-provider agent workspace |
| `Mintplex-Labs/anything-llm` | 68,994 | Local/Hybrid Agent Host | Unified workspace & tool runtime |
| `vercel-labs/skills` | 42,788 | Open Agent Skills CLI (`npx skills`) | Cross-agent skill installer & registry |
| `agentscope-ai/QwenPaw` | 38,581 | Multi-Agent Runtime | Tool sandboxing & execution |
| `langchain-ai/deepagents` | 31,858 | Deep Planning Harness | Subagent memory & long-horizon harnesses |
| `agentskills/agentskills` | 27,989 | Open Specification (`agentskills.io`) | `SKILL.md` progressive disclosure standard |
| `walkinglabs/learn-harness-engineering` | 27,013 | Harness Curriculum | Golden principles & agent legibility |
| `pydantic/pydantic-ai` | 21,601 | Typed Agent Framework | Schema-enforced structured outputs |
| `microsoft/SkillOpt` | 19,756 | Automated Skill Optimization | Trace-driven prompt/skill optimization |
| `HKUDS/DeepCode` | 16,899 | Autonomous Coding | Spec-to-repo synthesis |
| `aden-hive/hive` | 11,207 | Self-Evolving Harness | Failure-to-evolution closed-loop adaptation |
| `FailproofAI/failproofai` | 10,538 | Deterministic Destructive Guard | 240+ destructive Bash/PowerShell command corpus & benchmark |
| `revfactory/harness` | 9,439 | Harness Generator | Declarative harness scaffolding |
| `mvschwarz/openrig` | 9,053 | Multi-Harness Control Plane | SQLite-backed worker state, budget locks, and multi-harness rig orchestration |
| `gepa-ai/gepa` | 7,743 | Reflective Prompt Evolution | Trace reflection & HITL mutation gating |
| `microsoft/FreeHand` | 7,004 | Visual Loop Verification | Screenshot-to-DOM anti-slop feedback loop |
| `loopx-project/loopx` | 6,824 | Autonomous Verification Loop | Continuous test-eval-fix loops |
| `truefoundry/trueforge` | 6,706 | Production Agent Gateway | Budget routing & model observability |
| `ai-boost/awesome-harness-engineering` | 5,323 | Ecosystem Taxonomy | Reference index of CAR (Control-Agency-Runtime) tools |

## 2. Comparative Gap Analysis (`v6.0.0` Baseline vs Ecosystem SOTA)

| Dimension | `v6.0.0` Baseline | Ecosystem Best-in-Class | `v6.3.0` Target Upgrade |
| --- | --- | --- | --- |
| **Native IDE Distribution** | CLI copy + 3 adapters, 0 native plugin manifests | `ECC`, `anthropics/skills`, `gstack` multi-manifest discovery | 6 native manifests (`plugin.json`, `.claude-plugin/*`, `.cursor-plugin/*`, `.codex-plugin/*`, `.antigravity-plugin/*`, `gemini-extension.json`) + `validate-version-sync.py` parity |
| **Lean Entry & Ergonomics** | 7 heavy presets, 3 slash commands | `addyosmani`, `mattpocock`, `gstack` lean presets + 7 phase commands | `core-10` & `frontier-minimal` presets (9 total) + `/spec`, `/plan`, `/build`, `/test`, `/qa`, `/ship`, `/evolve` |
| **PR Proof & Cross-Model Review** | Manual checklist in workflows | `superpowers`, `gstack` automated PR proof bundles | `core/scripts/build-pr-evidence.py` + optional 2nd-opinion cross-model review gate |
| **Context Token Economics** | 3 static context profiles (`dev`, `research`, `review`), verbose tool stdout | `caveman` output compressor & terse profiles | `core/scripts/compress-tool-output.py` + `terse.md` & `frontier-minimal.md` |
| **Policy Guard Benchmark & Latency** | Regex rules in `check-policy.py`, unbenchmarked recall/FPR | `failproofai` 240+ destructive corpus & recall/FPR gates | `tests/evals/destructive-commands-corpus.jsonl` (240+ cases), `bench-policy-guard.py` (`>=98%` recall, `<=2%` FPR), `_POLICY_CACHE` |
| **Skill Hygiene & Evidence** | 199 skills without published per-skill evidence ledger | `agentskills.io` & `SkillOpt` bloat governance | `docs/skill-evidence-scorecard.md` + `docs/cut-skills.md` |
| **Self-Evolution Loop** | Manual trace review | `gepa`, `hive`, `SkillOpt` trace-to-proposal loops | `core/scripts/evolve-harness.py` (HITL-gated `evolution-proposal.json`, forbidden `eval`/`exec`/`shell=True` & policy-weakening checks) |
| **Multi-Harness Rig** | Single-harness scripts | `openrig` SQLite-backed multi-harness control plane | `core/scripts/rig-runner.py` (`.agent/rig-state.db`), `core/policies/rig.example.yaml`, `docs/multi-harness-rig.md` |
| **Visual Anti-Slop Loop** | Static UI checklist in `anti-ui-slop-finish-gate` | `impeccable` critique verbs + `FreeHand` visual diff loop | Structured Critique Vocabulary (`polish`, `bolder`, `critique`, `audit`) + Step 5 visual diff gate |
| **Windows Node 20 CI** | `tests/npm/*.test.mjs` glob fails on Windows Node 20 | Explicit portable file arguments | Explicit `tests/npm/cli.test.mjs tests/npm/cli-utils.test.mjs` across CI, Release, `package.json`, and docs |
