# Skill TDD & agentskills.io 3-Tier Standard

## 1. Red-Green-Refactor Lifecycle for Skills

1. **RED (Pressure Baseline)**: Test how an agent behaves under time pressure, authority pushback, or partial green signals *without* the new skill; capture verbatim rationalization phrases.
2. **GREEN (Minimal Intervention)**: Draft `SKILL.md` + `## Red Flags` table neutralizing only the observed gaps; back behavioral rules with deterministic pure-stdlib CLIs where possible.
3. **REFACTOR (Routing & Budget Tuning)**: Verify Layer 2 stays `< 200` lines / `< 20 KB` and test near-miss prompts (`tune` / `holdout`) via `core/scripts/validate-routing-collisions.py`.

## 2. Three-Tier Progressive Disclosure Model (`agentskills.io`)

- **Tier 1 (~80–100 tokens/skill)**: Frontmatter `name` + crisp `description` (`Use when ...`) loaded globally via `INDEX_TIER1.json`.
- **Tier 2 (< 200 lines)**: Core rules, process steps, checklist, red flags, failure modes, ASI guardrails, and contracts loaded only when activated.
- **Tier 3 (On-Demand)**: Extended guides (`references/*.md`), worked samples (`examples/*.md`), and offline verifiers (`scripts/*.py`).

## 3. Portable Multi-Harness Checks

- Ensure core workflows contain zero harness-locked tool slugs outside fenced examples.
- Align `allowed-tools` strictly with the owning role profile in `core/policies/action-boundaries.yaml`.
