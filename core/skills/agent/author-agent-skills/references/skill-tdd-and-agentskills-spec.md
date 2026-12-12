# Skill TDD & agentskills.io 3-Tier Standard

## 1. Red-Green-Refactor Lifecycle for Skills

1. **RED (Pressure Baseline)**: Test how an agent behaves under time pressure, authority pushback, or partial green signals *without* the new skill; capture verbatim rationalization phrases.
2. **GREEN (Minimal Intervention)**: Draft `SKILL.md` + `## Red Flags` table neutralizing only the observed gaps; back behavioral rules with deterministic pure-stdlib CLIs exposing `--help` and `--self-test`.
3. **REFACTOR (Routing & Budget Tuning)**: Verify Layer 2 stays `< 200` lines / `< 20 KB` and test near-miss prompts (`tune` / `holdout`) via `core/scripts/validate-routing-collisions.py`.

## 2. Antigravity Runtime Limits & Shared Customization Budget

| Bound | Limit | Enforcement / Design Implication |
|---|---|---|
| Per-read file ceiling | `800` lines / `46,080` bytes (`45 KiB`) | Any read beyond this drops bottom sections; keep `SKILL.md` well under `200` lines. |
| Preloaded body truncation | `24,000` bytes (`24 KB`) | Inline preloading strips content past `24 KB`; pack enforces stricter `< 20,000` bytes (`MAX_SKILL_BYTES`). |
| Shared customization budget | `20,000` tokens across skills, agents, workflows, MCP | Oversized descriptions trigger largest-first eviction down to name-only entries. Pack enforces `<= 160`-char `description` (`MAX_DESCRIPTION_CHARS`). |
| Directory & reference depth | Flat `references/*.md` (depth `1`) | Never nest subdirectories under `references/`; link each reference with a 1-line "when to read" hint. |
| Scripts as black boxes | `--help` before reading source | Instruct agents to execute `python scripts/<tool>.py --help` instead of consuming context reading implementation code. |

## 3. Negative Triggers & Third-Party Provenance

- **Negative Triggers (`description`)**: Append a brief contrast clause without echoing rare proper nouns of sibling skills, e.g., `Use when writing blog guides; not API runbooks.` or `Don't use for schema migrations (use create-migration).`
- **Third-Party Provenance (`metadata` / frontmatter)**: When vetting external skills (`validate-thirdparty-skills.py` / `skill-preflight-ast-check`), record `license` plus `source`, `source-commit`, and `lineage` so upstream diffs stay auditable.
- **Portable Multi-Harness Checks**: Keep workflows free of harness-locked tool slugs outside fenced examples; align `allowed-tools` strictly with `core/policies/action-boundaries.yaml`; export `.agents/skills/` for Remote Agents via `core/scripts/sync-antigravity-plugin.py --export-workspace-agents`.
