# Cursor Setup for Agent Skills

## Quick Start

```bash
# 1. Copy skills to Cursor config directory
cp -r agent-skills/core/skills ~/.cursor/skills/
cp -r agent-skills/overlays ~/.cursor/skills/overlays/

# 2. Add rules
cp agent-skills/adapters/cursor/rules.template.mdc ~/.cursor/rules/agent-skills.mdc

# 3. Restart Cursor, then run: @agent-skills sync
```

## Detailed Steps

1. **Skills Sync**
   - Copy `core/skills/` and `overlays/` to `~/.cursor/skills/`
   - Or use Cursor's built-in skill manager: `@agent-skills install`

2. **Rules Configuration (`.cursor/rules/*.mdc`)**
   - Copy `adapters/cursor/rules.template.mdc` to `~/.cursor/rules/agent-skills.mdc`
   - Customize `globs` and `alwaysApply` for your project
   - Add project-specific rules in `~/.cursor/rules/project.mdc`

3. **Agent Personas**
   - Define agents in `~/.cursor/agents/` as `.json` files
   - Reference skills via `skills: ["skill-name"]` in agent definition

4. **Verification**
   - Open Cursor Chat, type `@agent-skills` — should show skill list
   - Run `@agent-skills validate` to check configuration

## Configuration

- **Skills location**: `~/.cursor/skills/` (global) or `.cursor/skills/` (project)
- **Commands/shortcuts**: `@agent-skills` prefix in Chat; `/agent-skills` in Terminal
- **Rules integration**: `.cursor/rules/*.mdc` files auto-loaded by Cursor

## Troubleshooting

- **Skills not appearing**: Restart Cursor; check `~/.cursor/skills/` structure
- **Rules not applying**: Verify `.mdc` extension and valid frontmatter
- **Agent not found**: Check `~/.cursor/agents/` for valid JSON syntax

## Advanced

- **Per-agent config**: `~/.cursor/agents/<name>.json` with `model`, `tools`, `skills`
- **Model routing**: Set `model` in agent definition; Cursor routes automatically
- **Tool restrictions**: Use `allowedTools` array in agent definition
- **Hooks**: Add `adapters/cursor/hooks.template.json` to `.cursor/hooks/` for auto-sync
