# Getting Started with Agent Skills (Universal Guide)

## Quick Start

Install via npm CLI (`npx @vesviet/agent-skills`) or clone the repository directly:

```bash
# Option A: Install scoped skills via npm (Node.js >= 20)
npx --yes @vesviet/agent-skills@6.3.1 install --target cursor --preset review

# Option B: Clone and use locally
git clone https://github.com/vesviet/agent-skills.git
cd agent-skills
node bin/agent-skills.mjs list --presets
```

See [`docs/agent-install.md`](agent-install.md) for non-interactive setup, `.agent-skills.yaml` scoping, and runtime hook templates.

## Manual Skill Copy (Any Platform)

1. **Obtain the Pack**: Clone `https://github.com/vesviet/agent-skills.git` or install `@vesviet/agent-skills`.
2. **Place Skills in Your Tool's Config Directory**:
   - Core skills live under `core/skills/<category>/<skill>/SKILL.md` (185 skills across 22 categories).
   - Overlay skills live under `overlays/<overlay>/skills/<skill>/SKILL.md` (14 skills across 21 overlays).
3. **Add Root Context File**: Copy `AGENTS.md` to your repository root so any AI assistant discovers the rules, roles, and workflows.

## Platform-Specific Guides

| Platform | Guide |
|----------|-------|
| Claude Code | [claude-code-setup.md](claude-code-setup.md) |
| Cursor | [cursor-setup.md](cursor-setup.md) |
| Gemini CLI | [gemini-cli-setup.md](gemini-cli-setup.md) |
| Antigravity | [antigravity-setup.md](antigravity-setup.md) |
| OpenCode | [opencode-setup.md](opencode-setup.md) |
| Windsurf | [windsurf-setup.md](windsurf-setup.md) |
| GitHub Copilot | [copilot-setup.md](copilot-setup.md) |
| Codex | [codex-setup.md](codex-setup.md) |
| Kiro | [kiro-setup.md](kiro-setup.md) |
| CommandCode | [commandcode-setup.md](commandcode-setup.md) |

## Core Catalog

- **Roles (40)**: `core/roles/README.md` (`@<role>` invocations and skill toolboxes)
- **Skills (199)**: `core/skills/README.md` (185 core + 14 overlay skills)
- **Workflows (29)**: `core/workflows/README.md` (multi-step SOPs)
- **Contracts (63)**: `core/contracts/schemas/INDEX.md` (JSON Schema Draft 2020-12)
- **Overlays (21)**: `overlays/README.md` (14 repo-specific overlay skills)
- **Policies**: `core/policies/action-boundaries.yaml`, `data-classification.yaml`, `mcp-tool-map.yaml`

## Validation

Run the local verification suite from the `agent-skills` root (requires Python >= 3.12 and `requirements-dev.txt`):

```bash
python core/scripts/validate-all.py --parallel --format json
python core/scripts/validate-policies.py --strict --format json
python core/scripts/validate-routing-collisions.py
node --test tests/npm/*.test.mjs
python -m pytest tests/ -q
```

## Support

- **Issues**: https://github.com/vesviet/agent-skills/issues
- **Changelog**: `CHANGELOG.md`
