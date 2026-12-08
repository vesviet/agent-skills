# CommandCode Setup for Agent Skills

## Quick Start

```bash
# Install scoped skills into ~/.commandcode/skills (or project .commandcode/skills)
npx --yes @vesviet/agent-skills@6.3.0 install --path ~/.commandcode/skills --preset backend-api

# Copy AGENTS.md to project root
cp AGENTS.md /path/to/your/project/AGENTS.md
```

## Detailed Steps

1. **Skills Installation**: Install the required preset or taxonomies via `npx @vesviet/agent-skills@6.3.0 install --path <dest>`.
2. **Rules Integration**: Place `AGENTS.md` at your project root alongside `.agent-skills.yaml` if using repo-scoped presets.
3. **Verification**: Run `node bin/agent-skills.mjs list --json` in `agent-skills` to confirm the 199-skill, 29-workflow catalog.
