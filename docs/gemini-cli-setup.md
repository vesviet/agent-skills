# Gemini CLI Setup for Agent Skills

## Quick Start

```bash
# 1. Install scoped skills into ~/.gemini/skills (or project .gemini/skills)
npx --yes @vesviet/agent-skills@6.3.2 install --path ~/.gemini/skills --preset backend-api

# 2. Copy AGENTS.md as GEMINI.md at project root
cp AGENTS.md /path/to/your/project/GEMINI.md
```

## Detailed Steps

1. **Skills Installation**: Use `--path ~/.gemini/skills` or `--path .gemini/skills` with `--preset` or `--taxonomy` to keep context focused.
2. **Persistent Context (`GEMINI.md`)**: Copy `AGENTS.md` to your project root as `GEMINI.md` so Gemini CLI loads the role, skill, and workflow rules (`core/rules/code.md`).
3. **Verification**: Run `node bin/agent-skills.mjs list --json` in `agent-skills` to inspect the 199 skills, 40 roles, and 29 workflows.
