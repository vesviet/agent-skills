# Codex Setup for Agent Skills

## Quick Start

```bash
# 1. Install native plugin
codex plugin install agent-skills

# 2. Configure plugin directory
mkdir -p ~/.codex-plugin/agent-skills
cp -r agent-skills/core/skills ~/.codex-plugin/agent-skills/skills/
cp -r agent-skills/overlays ~/.codex-plugin/agent-skills/skills/overlays/

# 3. Use @ invocation
codex @agent-skills sync
```

## Detailed Steps

1. **Native Plugin Installation**
   - Run `codex plugin install agent-skills` from Codex registry
   - Or manual: copy skills to `~/.codex-plugin/agent-skills/skills/`

2. **Plugin Directory Structure**
   - `~/.codex-plugin/agent-skills/skills/core/` — core skills
   - `~/.codex-plugin/agent-skills/skills/overlays/` — overlay skills
   - `~/.codex-plugin/agent-skills/config.json` — plugin configuration

3. **`@` Invocation**
   - Use `@agent-skills <command>` in Codex CLI
   - Examples: `@agent-skills list`, `@agent-skills enable write-tests`, `@agent-skills workflow feature-delivery`

4. **Verification**
   - Run `codex @agent-skills list` — should show 199 skills
   - Run `codex @agent-skills workflow list` — should show 29 workflows

## Configuration

- **Skills location**: `~/.codex-plugin/agent-skills/skills/` (global) or `.codex-plugin/agent-skills/skills/` (project)
- **Commands/shortcuts**: `@agent-skills` prefix for all commands
- **Rules integration**: Plugin reads `AGENTS.md` from project root if present

## Troubleshooting

- **Plugin not found**: Run `codex plugin update` to refresh registry
- **Skills not loading**: Verify `~/.codex-plugin/agent-skills/skills/` structure
- **@ invocation fails**: Ensure plugin is enabled in `codex config`

## Advanced

- **Per-agent config**: `~/.codex-plugin/agent-skills/agents/<name>.json`
- **Model routing**: Set `model` in plugin config or agent definition
- **Tool restrictions**: Define `tools` array in agent config
- **Custom skills**: Place in `.codex-plugin/agent-skills/skills/custom/`
