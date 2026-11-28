# Agent Skills — Global Engineering Pack (Claude Code)

Pack version: **5.11.0** | Protocol: **A2A 1.0** | Adapter: `adapters/claude/`

Portable engineering pack (**40 Roles** | **193 Skills** [179 Core + 14 Overlays] | **25 Workflows** | **63 Data Contract Schemas** | **17 Packs** | **21 Overlays**), aligned with **OWASP ASI01–10**, **OWASP AST01–10** (lethal trifecta gate), **EU AI Act Article 50**, **A2A 1.0**, **MCP 2026-07-28** (stateless + OAuth 2.1 PKCE), **WCAG 2.2**, and **Core Web Vitals** (`INP < 200ms`).

## Mandatory Rules (Always-On)

Read and follow `core/rules/code.md` before ANY action:

- **META-RULE**: Before finalizing any response or executing a command (including bash/tool calls), verify the action against `core/rules/code.md`. If any step violates a rule, halt and ask the user for permission.
- Do NOT create a commit unless the user explicitly confirms; do NOT push, create tags, or publish releases without explicit confirmation.
- NEVER commit `.dev.vars`, `.env`, or local env files; verify `git status` and keep them in `.gitignore`.
- Repo-local rules override these defaults when explicitly present; prefer repo-local standards, templates, and workflows; do not invent conventions.
- Ensure all code changes pass local linters, unit tests, and build checks before committing.
- Do NOT expose secrets, credentials, or sensitive values, and do NOT mention agents, AI workflow, or internal process metadata in commits, changelogs, or release notes.
- Prefer no comment over comments that merely restate the code; keep code comments implementation-focused and within 3 lines unless required for doc comments, headers, or tooling directives.

## Policy-as-Code (Claude Code)

Before state-changing bash commands or tool calls:
1. Identify the active role (default: `agent-coordinator`), map the action in `core/policies/mcp-tool-map.yaml`, check `core/policies/action-boundaries.yaml` (`allowed` / `requires_approval` / `denied`), and classify outputs with `core/policies/data-classification.yaml`.
2. Configure `.claude/settings.json` from `adapters/claude/settings.template.json` for `PreToolUse` hooks, or run:
   `AGENT_SKILLS_ROOT=$(pwd) AGENT_ACTIVE_ROLE=<role> CURSOR_TOOL_NAME=<tool> python3 core/scripts/hooks/check-policy.py`
3. Slash commands (`adapters/claude/commands/`): `/check-policy`, `/coordinate`, `/review`.

## Role System (`core/roles/README.md`)

When assigned a Role:
1. Read `core/roles/role-standard.md` first, then `core/roles/<role-name>.md`.
2. Follow **SKILL TOOLBOX LOCK**: prefer Primary Skills directly; use Supporting Skills only in collaboration/delegation; outside skills require explicit user permission.
3. Follow **BOUNDARY LOCK**: decline tasks outside the role's core responsibilities and recommend the right role.

## A2A 1.0 (Claude Code)

1. Discover agents via `core/a2a/.well-known/agent-registry.json` and `core/a2a/registry/<role>.agent-card.json` (`python3 core/scripts/generate-a2a-registry.py`).
2. Emit structured JSON contracts from `core/contracts/schemas/` and follow `agent-a2a-protocol` (`a2a-task.json` with UUID v4 `task_id` → SSE `a2a-task-progress.json` → `a2a-artifact.json` + `a2a-task-status.json`; cancel via `state: canceled` + `cancel_reason`).
3. Delegate cross-role work via `agent-delegation` / `/agent-a2a-delegation`; obey `action-boundaries.yaml`, `data-classification.yaml`, and `mcp-tool-map.yaml`.
4. Coordinator publishes `coordination-plan.json` and per-phase `a2a-task.json`; use `agent-prompt-lifecycle` and `agent-semantic-memory` for durable sessions (`adapters/claude/CLAUDE_ADAPTER.md`).

## Skills, Workflows & Validation

- **Core skills (179 across 22 categories)** under `core/skills/` (`agent`, `foundation`, `backend`, `frontend`, `platform`, `commerce`, `security-data`, `documentation`, `education`, etc. — see `core/skills/README.md`).
- **Overlay-specific skills (14 across 21 overlays)** under `overlays/` — load only when needed (`overlays/README.md`).
- **Workflows (`core/workflows/README.md`)**: output a markdown checklist `[ ]` for all steps, process only ONE step at a time, mark `[x]` with results, and respect each step's `Role:` tag.
- **Validation**: `python3 core/scripts/validate-all.py` and `python3 core/scripts/generate-a2a-registry.py`.

## Quick Reference

| Need | Go to | Need | Go to |
|------|-------|------|-------|
| Rules & policy hook | `core/rules/code.md`, `core/scripts/hooks/check-policy.py` | Antigravity / Cursor / Codex | `adapters/antigravity/ANTIGRAVITY.md`, `adapters/cursor/README.md`, `core/codex/README.md` |
| Role standard & catalog | `core/roles/role-standard.md`, `core/roles/README.md` | Kiro / Kilo Code | `.kiro/steering/agent-skills.md`, `.kilocode/rules/agent-skills.md` |
| Skills & workflows | `core/skills/README.md`, `core/workflows/README.md` | Claude adapter & templates | `adapters/claude/CLAUDE_ADAPTER.md`, `adapters/claude/settings.template.json`, `adapters/claude/commands/` |
| A2A registry & cards | `core/a2a/.well-known/agent-registry.json`, `core/a2a/registry/` | Policies & overlays | `core/policies/action-boundaries.yaml`, `core/policies/mcp-tool-map.yaml`, `overlays/README.md` |

Last updated: 2026-09-10
