# Windsurf Setup for Agent Skills

## Quick Start

```bash
# Copy AGENTS.md to your project root
cp AGENTS.md /path/to/your/project/AGENTS.md

# Install scoped skills into Windsurf workspace rules/skills directory
npx --yes @vesviet/agent-skills@6.3.1 install --path /path/to/your/project/.windsurf/skills --preset backend-api
```

## Detailed Steps

1. **Rules Integration**: Place `AGENTS.md` (or `.windsurfrules` derived from `core/rules/code.md`) at the repository root.
2. **Skills Installation**: Install only the skills needed for your task via `--preset` or `--taxonomy` using `--path ~/.codeium/windsurf/skills` or `.windsurf/skills`.
3. **Verification**: Verify `.windsurf/skills/<skill>/SKILL.md` exists and run `python core/scripts/validate-rules.py` in the pack repo.
