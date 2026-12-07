# Kiro Setup for Agent Skills

## Quick Start

```bash
# 1. Copy skills to Kiro config
mkdir -p ~/.kiro/skills
cp -r agent-skills/core/skills ~/.kiro/skills/
cp -r agent-skills/overlays ~/.kiro/skills/overlays/

# 2. Configure steering
cp adapters/kiro/steering.template.md ~/.kiro/steering/agent-skills.md

# 3. Define agents
cp adapters/kiro/agents.template.json ~/.kiro/agents.json

# 4. Restart Kiro
```

## Detailed Steps

1. **Skills Directory (`.kiro/skills/`)**
   - Copy `core/skills/` and `overlays/` to `~/.kiro/skills/`
   - Kiro auto-discovers skills for agent use

2. **Steering Configuration**
   - Copy `adapters/kiro/steering.template.md` to `~/.kiro/steering/agent-skills.md`
   - Steering files guide Kiro's behavior across conversations
   - Add project-specific steering in `.kiro/steering/project.md`

3. **Agents Definition (`agents.json`)**
   - Copy `adapters/kiro/agents.template.json` to `~/.kiro/agents.json`
   - Define agents with `skills`, `model`, `tools`, `persona`
   - Agents available via `@agent-name` in Kiro chat

4. **Verification**
   - Open Kiro Chat, type `@` — should show defined agents
   - Run `@agent-skills validate` to confirm setup

## Configuration

- **Skills location**: `~/.kiro/skills/` (global) or `.kiro/skills/` (project)
- **Commands/shortcuts**: `@<agent-name>` in Kiro Chat; steering auto-applied
- **Rules integration**: `~/.kiro/steering/*.md` files provide persistent guidance

## Troubleshooting

- **Agents not showing**: Restart Kiro; check `~/.kiro/agents.json` syntax
- **Skills not found**: Verify `~/.kiro/skills/` structure matches source
- **Steering not applied**: Ensure steering files in `~/.kiro/steering/` with `.md` extension

## Advanced

- **Per-agent config**: `~/.kiro/agents.json` with per-agent `skills`, `model`, `tools`
- **Model routing**: Set `model` per agent in `agents.json`
- **Tool restrictions**: Define `allowedTools` per agent
- **Custom skills**: Place in `.kiro/skills/custom/` for project-local skills
