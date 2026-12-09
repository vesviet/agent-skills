# GitHub Copilot Setup for Agent Skills

## Quick Start

```bash
# Copy repository-wide Copilot instructions and AGENTS.md
mkdir -p /path/to/your/project/.github
cp .github/copilot-instructions.md /path/to/your/project/.github/copilot-instructions.md
cp AGENTS.md /path/to/your/project/AGENTS.md

# Install scoped skills into project .github/skills
npx --yes @vesviet/agent-skills@6.3.1 install --path /path/to/your/project/.github/skills --preset review
```

## Detailed Steps

1. **Repository Instructions**: `.github/copilot-instructions.md` and `AGENTS.md` in the workspace root configure role routing and mandatory rules (`core/rules/code.md`).
2. **Skills in Workspace**: Install focused skill subsets with `--preset` (`review`, `security-audit`, `debug`, `backend-api`, `frontend-ui`, `architect`) to `.github/skills`.
3. **Verification**: Confirm `.github/copilot-instructions.md` and `.github/skills/<skill>/SKILL.md` exist in your project.
