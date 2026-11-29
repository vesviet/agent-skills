# Agent Skills — Global Engineering Pack

Portable, language-agnostic engineering pack (**40 Roles** | **194 Skills** [180 Core + 14 Overlays] | **25 Workflows** | **63 Data Contract Schemas** | **17 Packs** | **21 Overlays**), aligned with **OWASP ASI01–10**, **OWASP AST01–10** (lethal trifecta gate), **EU AI Act Article 50** (`AIDisclosureBanner`, C2PA), **A2A 1.0**, **MCP 2026-07-28** (stateless + OAuth 2.1 PKCE), **WCAG 2.2**, and **Core Web Vitals** (`INP < 200ms`).

## Mandatory Rules (Always-On)

Read and follow `core/rules/code.md` before ANY action:

- **META-RULE**: Before finalizing any response or executing a command, verify the action against `core/rules/code.md`. If any step violates a rule, halt and ask the user for permission.
- Do NOT create a commit unless the user explicitly confirms; do NOT push, tag, or publish without explicit confirmation.
- NEVER commit `.dev.vars`, `.env`, or local env files; keep them in `.gitignore`.
- Repo-local rules override these defaults when explicitly present; prefer repo-local standards over defaults.
- Ensure all code changes pass local linters, unit tests, and build checks before creating a commit (exit code 0 locally; never depend on unversioned/gitignored `tmp/`).
- Do NOT expose secrets, credentials, or sensitive values, and do NOT mention agents, AI workflow, or internal process metadata in commits, changelogs, or release notes.
- Prefer no comment over comments that merely restate the code; keep code comments implementation-focused and within 3 lines unless required for doc comments, headers, or tooling directives.

## Role System (`core/roles/README.md`)

When assigned a Role:
1. Read `core/roles/role-standard.md` first, then `core/roles/<role-name>.md`.
2. Follow **SKILL TOOLBOX LOCK**: prefer Primary Skills directly; use Supporting Skills only in collaboration/delegation; skills outside the Toolbox require explicit user permission.
3. Follow **BOUNDARY LOCK**: decline tasks outside the role's core responsibilities and recommend the right role.

## A2A 1.0 & Antigravity (pack 5.11.0)

1. Apply `adapters/antigravity/ANTIGRAVITY.md` and `.antigravity/rules.md` (`adapters/antigravity/rules.template.md`).
2. Discover roles via `core/a2a/.well-known/agent-registry.json` and `*.agent-card.json` (`python3 core/scripts/generate-a2a-registry.py`).
3. Output structured JSON contracts from `core/contracts/schemas/` and execute `agent-a2a-protocol` (`a2a-task.json` → `a2a-task-progress.json` → `a2a-artifact.json` / `a2a-task-status.json`).
4. Delegate cross-role work with `agent-delegation` / `/agent-a2a-delegation`; obey `core/policies/action-boundaries.yaml`, `data-classification.yaml`, and `mcp-tool-map.yaml` before state changes.
5. Use `agent-prompt-lifecycle` and `agent-semantic-memory` for durable sessions (`core/prompts/golden/`); optional Cursor hooks in `adapters/cursor/hooks.template.json`.

## Skills & Workflows

- **Core skills (180 across 22 categories)** under `core/skills/` (`agent`, `foundation`, `meetings-analysis`, `repo-ops`, `content`, `backend`, `frontend`, `platform`, `commerce`, `security-data`, `mmo`, `documentation`, `education`, etc. — see `core/skills/README.md`).
- **Optional repo-specific skills (14 across 21 overlays)** under `overlays/` — load only when the active repo uses them (`overlays/README.md`).
- **Workflows (`core/workflows/README.md`)**: output a markdown checklist `[ ]` for all steps, process only ONE step at a time, mark `[x]` with results, and respect each step's `Role:` tag.

## Quick Reference

| Need | Go to | Need | Go to |
|------|-------|------|-------|
| Rules | `core/rules/code.md` | Antigravity adapter | `adapters/antigravity/ANTIGRAVITY.md` |
| Role standard & catalog | `core/roles/role-standard.md`, `core/roles/README.md` | Cursor / Claude / Codex | `adapters/cursor/README.md`, `adapters/claude/CLAUDE_ADAPTER.md`, `core/codex/README.md` |
| Skills & workflows | `core/skills/README.md`, `core/workflows/README.md` | Kiro / Kilo Code | `.kiro/steering/agent-skills.md`, `.kilocode/rules/agent-skills.md` |
| A2A registry & policies | `core/a2a/.well-known/agent-registry.json`, `core/policies/action-boundaries.yaml` | Overlays | `overlays/README.md` |

Last updated: 2026-09-01
