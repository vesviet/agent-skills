# Claude Code Setup for Agent Skills

## Quick Start

```bash
# Install via marketplace or local development
# 1. Open VS Code/Claude Code
# 2. Install "Agent Skills" extension from marketplace
# 3. Run: `/skills sync` to download core skills
# 4. Run: `/skills enable <skill-name>` to activate skills
```

## Detailed Steps

1. **Marketplace Installation**
   - Open VS Code Extensions (Ctrl+Shift+X)
   - Search "Agent Skills" and install
   - Reload window when prompted

2. **Local Development Installation**
   - Clone the agent-skills repository
   - Run `npm install` in the extension directory
   - Press F5 to launch Extension Development Host
   - In the host window, run `/skills sync`

3. **SSH Workaround for Remote Development**
   - Ensure SSH agent forwarding is enabled: `ssh -A user@host`
   - In remote VS Code, run `/skills sync --remote`
   - Skills sync to `~/.vscode/extensions/agent-skills-*/skills/`

4. **Slash Commands**
   - `/skills list` — List available skills
   - `/skills enable <name>` — Enable a skill
   - `/skills disable <name>` — Disable a skill
   - `/skills sync` — Sync skills from registry
   - `/workflow <name>` — Run a workflow
   - `/agent <name>` — Switch agent persona

## Configuration

- **Skills location**: `~/.vscode/extensions/agent-skills-*/skills/` (marketplace) or workspace `.vscode/skills/` (local)
- **Commands/shortcuts**: All commands prefixed with `/skills` or `/workflow`
- **Rules integration**: Adds `.cursorrules` and `AGENTS.md` to workspace root on first sync

## Troubleshooting

- **Skills not loading**: Run `/skills sync --force` to force re-download
- **Permission errors**: Ensure workspace is trusted (VS Code: "Trust Workspace")
- **SSH sync fails**: Verify SSH agent forwarding; try `/skills sync --local-only`
- **Command not found**: Reload VS Code window after installation

## Advanced

- **Per-agent config**: Create `.claude/agents/<agent-name>.json` for custom agent definitions
- **Model routing**: Configure in `.claude/settings.json` with `modelRouting` key
- **Tool restrictions**: Define `allowedTools` per agent in agent definition file
- **Custom skills**: Place skill directories in `.claude/skills/` for project-local skills
