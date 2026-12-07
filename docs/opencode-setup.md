# OpenCode Setup for Agent Skills

## Quick Start

```bash
# 1. Copy skills to OpenCode config
mkdir -p ~/.opencode/skills
cp -r agent-skills/core/skills ~/.opencode/skills/
cp -r agent-skills/overlays ~/.opencode/skills/overlays/

# 2. Add AGENTS.md
cp agent-skills/AGENTS.md ~/.opencode/AGENTS.md

# 3. Run with built-in skill tool
opencode --skill=agent-skills
```

## Detailed Steps

1. **Skills Directory (`.opencode/skills/`)**
   - Copy `core/skills/` and `overlays/` to `~/.opencode/skills/`
   - OpenCode auto-discovers skills in this directory

2. **AGENTS.md Integration**
   - Copy `AGENTS.md` from agent-skills root to `~/.opencode/AGENTS.md` (global) or project root (local)
   - OpenCode loads AGENTS.md as system context

3. **Built-in `skill` Tool**
   - Use `skill <name>` in OpenCode to load a skill dynamically
   - Example: `skill write-tests` loads the write-tests skill
   - Skills persist for session duration

4. **Verification**
   - Run `opencode skills list` — should show available skills
   - Run `opencode workflow list` — should show available workflows

## Configuration

- **Skills location**: `~/.opencode/skills/` (global) or `.opencode/skills/` (project)
- **Commands/shortcuts**: `opencode --skill=<name>`, `skill <name>` in session
- **Rules integration**: `AGENTS.md` in config or project root

## Troubleshooting

- **Skills not loading**: Verify `~/.opencode/skills/` structure matches `core/skills/`
- **AGENTS.md ignored**: Ensure file is in `~/.opencode/` or project root
- **Skill tool fails**: Check skill name matches SKILL.md `name:` field exactly

## Advanced

- **Per-agent config**: `~/.opencode/agents/<name>.json` with `skills`, `model`, `tools`
- **Model routing**: Set `defaultModel` in `~/.opencode/config.json`
- **Tool restrictions**: Define `permissions` in agent config
- **Custom skills**: Place in `.opencode/skills/custom/` for project-local skills
