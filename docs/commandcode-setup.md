# CommandCode Setup for Agent Skills

## Quick Start

```bash
# 1. Install native command
cmd skills install agent-skills

# 2. Verify installation
cmd skills list
```

## Detailed Steps

1. **Native `cmd skills` Command**
   - Run `cmd skills install agent-skills` — downloads from registry
   - Or `cmd skills install /path/to/agent-skills` for local
   - Skills installed to `~/.cmd/skills/agent-skills/`

2. **Skills Management**
   - `cmd skills list` — list all available skills
   - `cmd skills enable <name>` — enable a skill for current session
   - `cmd skills disable <name>` — disable a skill
   - `cmd skills sync` — sync with registry for updates

3. **Workflow Execution**
   - `cmd workflow <name>` — run a workflow
   - `cmd workflow feature-delivery` — runs feature-delivery workflow
   - Workflows use skills from installed skill set

4. **Verification**
   - `cmd skills list | wc -l` — should show 199 skills
   - `cmd workflow list` — should show 29 workflows

## Configuration

- **Skills location**: `~/.cmd/skills/agent-skills/` (global) or `.cmd/skills/` (project)
- **Commands/shortcuts**: `cmd skills <command>`, `cmd workflow <name>`
- **Rules integration**: CommandCode reads `AGENTS.md` from project root

## Troubleshooting

- **Command not found**: Ensure `cmd` CLI is installed and in PATH
- **Skills not syncing**: Run `cmd skills sync --force` to force refresh
- **Workflow fails**: Check `cmd workflow <name> --dry-run` for validation

## Advanced

- **Per-agent config**: `~/.cmd/agents/<name>.json` with custom `skills`, `model`
- **Model routing**: Set `defaultModel` in `~/.cmd/config.json`
- **Tool restrictions**: Define `permissions` in agent config
- **Custom skills**: Place in `.cmd/skills/custom/` for project-local skills
