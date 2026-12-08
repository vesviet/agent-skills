# OpenCode Setup for Agent Skills

## Quick Start

```bash
# 1. Install scoped skills into ~/.opencode/skills (or project .opencode/skills)
npx --yes @vesviet/agent-skills@6.3.0 install --path ~/.opencode/skills --preset backend-api

# 2. Copy AGENTS.md to OpenCode config or project root
cp AGENTS.md /path/to/your/project/AGENTS.md
```

## Detailed Steps

1. **Skills Directory**: Install selected skills with `--path ~/.opencode/skills` (global) or `--path .opencode/skills` (project).
2. **AGENTS.md Integration**: OpenCode reads `AGENTS.md` from project root (40 roles, 199 skills, 29 workflows).
3. **Verification**: Confirm `.opencode/skills/<skill>/SKILL.md` is present and check `node bin/agent-skills.mjs list --presets`.
