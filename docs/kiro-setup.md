# Kiro Setup for Agent Skills

## Quick Start

```bash
# Install scoped skills into ~/.kiro/skills (or project-local .kiro/skills)
npx --yes @vesviet/agent-skills@6.3.1 install --path ~/.kiro/skills --preset backend-api

# Copy existing Kiro steering file from this repository
mkdir -p /path/to/your/project/.kiro/steering
cp .kiro/steering/agent-skills.md /path/to/your/project/.kiro/steering/agent-skills.md
```

## Detailed Steps

1. **Steering Rules**: Use `.kiro/steering/agent-skills.md` as the steering entrypoint for Kiro.
2. **Skills Directory**: Install selected skills to `~/.kiro/skills` or project `.kiro/skills` using `--path`.
3. **Hooks & Policies**: Reference `core/policies/action-boundaries.yaml` and `.kiro/hooks/` (when present in the repo) for policy enforcement.

## Verification

```bash
node bin/agent-skills.mjs list --presets --json
python core/scripts/validate-rules.py
```
