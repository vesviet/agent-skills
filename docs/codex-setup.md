# Codex Setup for Agent Skills

## Quick Start

```bash
# Install a scoped preset into ~/.codex/skills
npx --yes @vesviet/agent-skills@6.0.0 install --target codex --preset backend-api

# Copy AGENTS.md and Codex config template into your project
cp AGENTS.md /path/to/your/project/AGENTS.md
mkdir -p /path/to/your/project/.codex
cp core/codex/config.template.toml /path/to/your/project/.codex/config.toml
```

## Detailed Steps

1. **Adapter & Config**: See `core/codex/README.md`, `core/codex/config.template.toml`, and `core/codex/.a2a-config.json`.
2. **Skills Location**: `~/.codex/skills` (via `--target codex`) or `.codex/skills` (via `--path .codex/skills`).
3. **Rules Integration**: Codex automatically reads `AGENTS.md` at repository root (40 roles, 199 skills, 29 workflows).

## Verification

```bash
node bin/agent-skills.mjs install --target codex --preset debug --json
python core/scripts/validate-version-sync.py
```
