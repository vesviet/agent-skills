# Gemini CLI Setup for Agent Skills

## Quick Start

```bash
# 1. Install native skills
gemini skills install agent-skills

# 2. Create persistent context
cp agent-skills/AGENTS.md GEMINI.md

# 3. Run with skills enabled
gemini --skills=agent-skills
```

## Detailed Steps

1. **Native Skills Installation**
   - Run `gemini skills install agent-skills` (downloads from registry)
   - Or `gemini skills install /path/to/agent-skills` for local
   - Skills installed to `~/.gemini/skills/agent-skills/`

2. **Persistent Context (`GEMINI.md`)**
   - Copy `AGENTS.md` from agent-skills root to project root as `GEMINI.md`
   - Gemini CLI auto-loads `GEMINI.md` as system prompt context
   - Add project-specific instructions below the imported content

3. **Verification**
   - Run `gemini skills list` — should show 199 skills
   - Run `gemini workflow list` — should show 29 workflows

## Configuration

- **Skills location**: `~/.gemini/skills/agent-skills/` (global) or `.gemini/skills/` (project)
- **Commands/shortcuts**: `gemini skills <command>`, `gemini workflow <name>`
- **Rules integration**: `GEMINI.md` in project root provides persistent context

## Troubleshooting

- **Skills not found**: Run `gemini skills update` to refresh registry
- **GEMINI.md not loading**: Ensure file is in project root (not subdirectory)
- **Permission denied**: Check `~/.gemini/` permissions; try `gemini skills install --user`

## Advanced

- **Per-agent config**: `~/.gemini/agents/<name>.json` with custom `model`, `tools`, `skills`
- **Model routing**: Set `defaultModel` in `~/.gemini/settings.json`
- **Tool restrictions**: Define `toolPermissions` in agent config or `GEMINI.md`
- **Custom skills**: Place in `.gemini/skills/custom/` for project-local skills
