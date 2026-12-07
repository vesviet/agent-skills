# Windsurf Setup for Agent Skills

## Quick Start

```bash
# 1. Inject rules config
cp adapters/windsurf/rules.template.json ~/.codeium/windsurf/rules.json

# 2. Restart Windsurf
# 3. Skills auto-loaded via rules config
```

## Detailed Steps

1. **Rules Config Injection**
   - Copy `adapters/windsurf/rules.template.json` to `~/.codeium/windsurf/rules.json`
   - Edit `rules.json` to point to your agent-skills installation path
   - Windsurf loads rules on startup and applies to all conversations

2. **Skills Discovery**
   - Rules config references `core/skills/` and `overlays/` paths
   - Windsurf indexes skills for autocomplete and agent suggestions

3. **Verification**
   - Open Windsurf Chat, type `@` — should show agent-skills agents
   - Run `@agent-skills validate` to confirm configuration

## Configuration

- **Skills location**: Referenced via `rules.json` `skillsPath` array
- **Commands/shortcuts**: `@agent-skills` in Chat; Windsurf Cascade for workflows
- **Rules integration**: `~/.codeium/windsurf/rules.json` governs behavior

## Troubleshooting

- **Rules not applying**: Restart Windsurf after editing `rules.json`
- **Skills not indexed**: Verify `skillsPath` in `rules.json` points to correct directory
- **Agents not showing**: Check `agents` array in `rules.json` for valid role names

## Advanced

- **Per-agent config**: Define custom agents in `rules.json` `agents` section
- **Model routing**: Set `model` per agent in `rules.json`
- **Tool restrictions**: Use `toolPermissions` in agent definition
- **Custom skills**: Add paths to `skillsPath` array in `rules.json`
