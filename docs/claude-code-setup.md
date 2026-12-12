# Claude Code Setup for Agent Skills

## Quick Start

```bash
# Install a scoped preset directly into ~/.claude/skills
npx --yes @vesviet/agent-skills@6.3.2 install --target claude --preset backend-api

# Or copy CLAUDE.md and hook settings template into your repository
cp CLAUDE.md /path/to/your/project/CLAUDE.md
mkdir -p /path/to/your/project/.claude
cp adapters/claude/settings.template.json /path/to/your/project/.claude/settings.json
```

## Detailed Steps

1. **Adapter Entrypoint**: Read `adapters/claude/CLAUDE_ADAPTER.md` and copy root `CLAUDE.md` into your workspace.
2. **Skills Installation**: Use `npx @vesviet/agent-skills install --target claude --preset <preset>` (or `--path .claude/skills` for project-local skills).
3. **Runtime Hooks (`SessionStart`, `PreToolUse`, `PostToolUse`, `Stop`)**:
   - Merge `adapters/claude/settings.template.json` into `.claude/settings.json`.
   - When running hooks from a consumer repository, export `AGENT_SKILLS_ROOT=/path/to/agent-skills`.
4. **Slash Commands**: Repo-local command templates live under `adapters/claude/commands/`.

## Verification

```bash
node bin/agent-skills.mjs install --target claude --preset review --json
python core/scripts/hooks/check-policy.py --self-test
```
