# Copilot Setup for Agent Skills

## Quick Start

```bash
# 1. Configure agents as personas
mkdir -p .github
cp adapters/copilot/copilot-instructions.template.md .github/copilot-instructions.md

# 2. Add skills to workspace
cp -r agent-skills/core/skills .github/skills/
cp -r agent-skills/overlays .github/skills/overlays/

# 3. Reload Copilot Chat
```

## Detailed Steps

1. **Agents as Personas**
   - Copy `adapters/copilot/copilot-instructions.template.md` to `.github/copilot-instructions.md`
   - Define personas in `copilot-instructions.md` referencing agent-skills roles
   - Example: `@solution-architect`, `@qa-engineer`, `@security-engineer`

2. **Skills in Workspace**
   - Copy `core/skills/` and `overlays/` to `.github/skills/`
   - Copilot indexes skills for context-aware suggestions

3. **Verification**
   - Open Copilot Chat, type `@` — should show defined personas
   - Ask `@solution-architect plan technical delivery` — should use plan-technical-delivery skill

## Configuration

- **Skills location**: `.github/skills/` (workspace) or `~/.github/skills/` (global)
- **Commands/shortcuts**: `@<persona>` in Copilot Chat
- **Rules integration**: `.github/copilot-instructions.md` provides persistent instructions

## Troubleshooting

- **Personas not appearing**: Restart VS Code; check `.github/copilot-instructions.md` syntax
- **Skills not indexed**: Verify `.github/skills/` structure; wait for indexing to complete
- **Context not applied**: Ensure `copilot-instructions.md` is in `.github/` directory

## Advanced

- **Per-agent config**: Define custom personas in `copilot-instructions.md` with `skills`, `model`
- **Model routing**: Copilot uses workspace default; override per persona not yet supported
- **Tool restrictions**: Use `allowedTools` in persona definition (experimental)
- **Custom skills**: Place in `.github/skills/custom/` for project-local skills
