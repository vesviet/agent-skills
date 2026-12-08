# Cursor Setup for Agent Skills

## Quick Start

```bash
# Install a scoped preset directly into ~/.cursor/skills
npx --yes @vesviet/agent-skills@6.3.0 install --target cursor --preset review

# Copy global rules and runtime hooks into your repository
cp .cursorrules /path/to/your/project/.cursorrules
mkdir -p /path/to/your/project/.cursor
cp adapters/cursor/hooks.template.json /path/to/your/project/.cursor/hooks.json
```

## Detailed Steps

1. **Rules Configuration**: Copy `.cursorrules` (and optionally `.cursor/rules/agent-skills.md`) into your repository root.
2. **Skills Installation**: Install all or preset-scoped skills into `~/.cursor/skills` via `--target cursor`, or project-local `.cursor/skills` via `--path .cursor/skills`.
3. **Runtime Hooks**: Use `adapters/cursor/hooks.template.json` (see `adapters/cursor/README.md`) to wire `sessionStart`, `preToolUse`, `postToolUse`, and `stop` gates.

## Verification

```bash
node bin/agent-skills.mjs install --target cursor --preset review --json
python core/scripts/hooks/finish-gate.py --self-test
```
