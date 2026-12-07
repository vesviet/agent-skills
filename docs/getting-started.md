# Getting Started with Agent Skills (Universal Guide)

## Quick Start

```bash
# Universal manual installation (works on any platform)
git clone https://github.com/your-org/agent-skills.git
cd agent-skills

# Copy skills to your preferred location
mkdir -p ~/.agent-skills
cp -r core/skills ~/.agent-skills/
cp -r overlays ~/.agent-skills/

# Add AGENTS.md to your project
cp AGENTS.md /path/to/your/project/AGENTS.md
```

## Universal Manual Skill Copy

If your platform isn't listed above, you can manually integrate Agent Skills:

1. **Download the Pack**
   - Clone or download the agent-skills repository
   - Extract `core/skills/` (185 core skills) and `overlays/` (14 overlay skills)

2. **Place in Your Tool's Config Directory**
   - Find your tool's configuration directory (usually `~/.config/<tool>/`, `~/.<tool>/`, or project-local `.<tool>/`)
   - Create a `skills/` subdirectory
   - Copy the skills there preserving directory structure

3. **Add Root Context File**
   - Copy `AGENTS.md` to your project root
   - This provides the rules, role system, and skill catalog to any AI assistant

4. **Verify**
   - Check that your tool can reference skills by name
   - Test with a simple skill like `write-tests` or `plan-technical-delivery`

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

## Configuration Overview

### Skills Location
- **Global**: `~/.config/<tool>/skills/agent-skills/` or `~/.<tool>/skills/`
- **Project**: `<project>/.<tool>/skills/` or `<project>/skills/`
- **Structure**: Must preserve `core/skills/<category>/<skill>/SKILL.md` and `overlays/<pack>/<category>/<skill>/SKILL.md`

### Commands/Shortcuts
Each platform has its own command prefix:
- Claude Code: `/skills`, `/workflow`, `/agent`
- Cursor: `@agent-skills`, `/agent-skills`
- Gemini CLI: `gemini skills`, `gemini workflow`
- Antigravity: A2A JSON-RPC (`a2a-task.json`)
- OpenCode: `opencode --skill=`, `skill `
- Windsurf: `@agent-skills` in chat
- Copilot: `@<persona>` in chat
- Codex: `@agent-skills `
- Kiro: `@<agent-name>` in chat
- CommandCode: `cmd skills`, `cmd workflow`

### Rules Integration
- **AGENTS.md** in project root: Universal context file loaded by all platforms
- **Platform-specific rules**: `.cursorrules`, `.claude/rules.md`, `.github/copilot-instructions.md`, etc.
- **Policy files**: `core/policies/action-boundaries.yaml`, `data-classification.yaml`, `mcp-tool-map.yaml`

## Core Concepts

### Roles (40)
Specialized personas with primary/supporting skill toolboxes. See `core/roles/README.md`.

### Skills (199)
Atomic capabilities organized in 22 categories. See `core/skills/README.md`.

### Workflows (29)
Multi-step processes with checklists, roles, and contracts. See `core/workflows/README.md`.

### Contracts (63)
JSON schemas for structured handoffs. See `core/contracts/schemas/INDEX.md`.

### Overlays (14 skills across 21 packs)
Repo-specific extensions. Load only when needed. See `overlays/README.md`.

## First Workflow Run

Try the feature delivery workflow:

```bash
# Platform-agnostic (if your tool supports workflows)
<your-tool> workflow feature-delivery

# Or manually follow the steps in core/workflows/feature-delivery.md
# 1. Spec Review and Contract Freeze
# 2. Test Authoring (Red Stage)
# 3. Implementation (Green Stage)
# 4. Sandbox Execution and Mutation Verification
# 5. Adversarial Code Review
# 6. Parallel Review Personas
# 7. HITL Approval and Delivery Gate
```

## Validation

Run the validation suite to verify your setup:

```bash
# From agent-skills root
python3 core/scripts/validate-workflows.py
python3 core/scripts/validate-all.py --format sarif
python3 core/scripts/validate-routing.py
npm test
python -m pytest tests/
```

All should pass with 0 errors.

## Troubleshooting

### Skills Not Found
- Verify directory structure: `skills/<category>/<skill>/SKILL.md` exists
- Check `SKILL.md` has valid `name:` field matching expected skill name
- Restart your tool to reload skill index

### Rules Not Applying
- Ensure `AGENTS.md` is in project root (not subdirectory)
- Check platform-specific rules file location and syntax
- Verify tool is configured to load rules from that location

### Workflow Validation Fails
- Run `python3 core/scripts/validate-workflows.py` for details
- Common issues: missing sections, unknown skill/role references, non-sequential steps
- Fix workflow file or add missing skill/role

### A2A/Registry Issues (Antigravity)
- Run `python3 core/scripts/generate-a2a-registry.py` to regenerate
- Check `core/a2a/.well-known/agent-registry.json` exists and has 40 agents
- Verify registry server accessible at configured URL

## Advanced Customization

### Custom Skills
Create `<project>/skills/custom/<category>/<skill>/SKILL.md` following the skill schema.

### Custom Roles
Create `<project>/roles/<role-name>.md` following `core/roles/role-standard.md`.

### Custom Workflows
Create `<project>/workflows/<name>.md` following `core/workflows/README.md` authoring standard.

### Model Routing
Configure per-platform to route specific tasks to specific models.

### Tool Restrictions
Define allowed tools per role/agent in platform config or AGENTS.md.

## Resources

- **Full Documentation**: `agent-skills/AGENTS.md`
- **Skill Catalog**: `core/skills/README.md`
- **Workflow Catalog**: `core/workflows/README.md`
- **Role Catalog**: `core/roles/README.md`
- **Contract Schemas**: `core/contracts/schemas/INDEX.md`
- **Overlay Index**: `overlays/README.md`
- **Rules**: `core/rules/code.md`
- **Policies**: `core/policies/*.yaml`

## Support

- **Issues**: Report at https://github.com/your-org/agent-skills/issues
- **Discussions**: https://github.com/your-org/agent-skills/discussions
- **Changelog**: `CHANGELOG.md` in repository root
