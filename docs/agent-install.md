# Non-Interactive Agent & CLI Installation Guide

Install `@vesviet/agent-skills` (`6.3.0`) non-interactively into any repository or coding environment without prompts.

## Paste-to-Agent Non-Interactive Setup

Copy and run one of the following blocks inside the target workspace (requires Node.js >= 20 and Python >= 3.10 for validators and runtime hooks):

```bash
# 1. Install the npm CLI package
npm install --no-audit --no-fund @vesviet/agent-skills@6.3.0

# 2. Install a scoped preset directly into your agent skills directory
npx --yes @vesviet/agent-skills@6.3.0 install --target claude --preset backend-api --json
```

If you are running directly from a cloned `agent-skills` repository:

```bash
node scripts/check-npm-version-sync.mjs
node bin/agent-skills.mjs list --presets --json
node bin/agent-skills.mjs install --target cursor --preset review --json
```

## Supported CLI Targets (`--target`)

| Target | Resolved Destination | Notes |
|---|---|---|
| `antigravity` | `$HOME/.gemini/config/plugins/agent-skills/skills` | Antigravity plugin skills directory |
| `claude` | `$HOME/.claude/skills` | Claude Code user skills directory |
| `cursor` | `$HOME/.cursor/skills` | Cursor user skills directory |
| `codex` | `$HOME/.codex/skills` | OpenAI Codex user skills directory |
| `zcode` | `$HOME/.zcode/skills` | Zcode user skills directory |
| `generic` | `./agent-skills` | Relative to current working directory |

Use `--path <dir>` to override `--target` and install to any custom directory. On Windows, if `HOME` is unset or empty, the CLI falls back to `USERPROFILE` (and `os.homedir()` when neither environment variable is defined).

## Task-First Presets (`--preset`)

Presets load focused subsets from `core/policies/harness-presets.json` without copying all 199 skills into active context:

| Preset | Skills | Roles | Hook Profile | Purpose |
|---|---|---|---|---|
| `review` | 8 | 3 | `standard` | Code, service, security, and quality-gate reviews |
| `security-audit` | 11 | 2 | `strict` | Threat modeling, OWASP ASI/AST10, red-teaming, secrets |
| `debug` | 10 | 3 | `standard` | Root-cause analysis, profiling, observability, regression tests |
| `backend-api` | 15 | 3 | `standard` | API endpoints, migrations, auth, caching, MCP servers |
| `frontend-ui` | 18 | 3 | `standard` | UI components, design systems, accessibility, browser tests |
| `architect` | 14 | 4 | `strict` | System design, multi-agent decomposition, delivery plans |
| `full` | 199 | 40 | `standard` | Complete catalog (185 core + 14 overlay skills) |

## Per-Repository Scoping (`.agent-skills.yaml`)

Create `.agent-skills.yaml` at your repository root (auto-discovered by both `bin/agent-skills.mjs` and `core/scripts/profile-scope.py`) or pass `--config <path>`:

```yaml
preset: security-audit
target: cursor
hook_profile: strict
skills:
  - write-tests
exclude_skills:
  - red-team-ai-system
```

Precedence rules:
- `--path` overrides `--target`, which overrides `config.target`.
- `--preset` overrides `config.preset` / `config.profile`.
- `exclude_skills` is subtracted after resolving the preset or explicit `skills` list.
- `taxonomies` expands to member skills only when `config.skills` is empty and no preset is active.

## Manual Hook & Pre-Commit Template Installation

This pack **never** overwrites `.git/hooks/` automatically. Install runtime and Git hook templates manually when needed:

1. **Cursor hooks**: copy `adapters/cursor/hooks.template.json` to `.cursor/hooks.json` in your target repository (`PreToolUse`, `PostToolUse`, `Stop`).
2. **Claude Code hooks**: merge `adapters/claude/settings.template.json` into `.claude/settings.json` (`SessionStart`, `PreToolUse`, `PostToolUse`, `Stop`).
3. **Git pre-commit diff auditor**: install manually without overwriting existing hooks unless intended:

```sh
cp adapters/git/pre-commit.template .git/hooks/pre-commit
chmod +x .git/hooks/pre-commit
```

When running hooks from an external repository, export `AGENT_SKILLS_ROOT=/path/to/agent-skills`.

## Deterministic Verification

Run the local verification suite after installation or configuration changes:

```bash
python core/scripts/validate-all.py --parallel --format json
python core/scripts/validate-policies.py --strict --format json
node scripts/check-npm-version-sync.mjs
node --test tests/npm/cli.test.mjs tests/npm/cli-utils.test.mjs
python -m pytest tests/ -q
```
