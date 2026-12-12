---
name: author-agent-skills
description: Author or refactor SKILL.md (<200 lines) via skill TDD, 3-tier progressive disclosure, pure-stdlib AST audit, and routing checks. Use when building skills.
allowed-tools: ['read_file', 'write_file', 'edit_file', 'create_file', 'search_code', 'run_tests', 'run_linter', 'run_build']
version: 1.0.0
---

# Author Agent Skills

Create modular, high-leverage `SKILL.md` capabilities that survive adversarial pressure, route accurately across large skill catalogs, and stay token-compact under 3-tier progressive disclosure.

## When to Use

- Designing or creating a new core or overlay skill directory (`SKILL.md`, `references/`, `examples/`, `scripts/`)
- Applying Red-Green-Refactor TDD to harden an existing skill against rationalizations
- Disambiguating overlapping skill descriptions flagged by routing collision audits
- Auditing new skill scripts for pure-stdlib AST safety and multi-harness portability (Antigravity, Claude Code, Cursor, Codex)

## Core Rules

1. **Red-Green-Refactor Skill TDD (Never Author Blind)**:
   - **RED**: Run or author a concrete pressure scenario (`tests/pressure-scenarios/`) demonstrating how an agent rationalizes skipping discipline without the skill.
   - **GREEN**: Write a lean `SKILL.md` (`< 200` lines, `< 20 KB`) with a `"Use when"` description clause and a 4-row `## Red Flags` table neutralizing every observed rationalization.
   - **REFACTOR**: Run `validate-routing-collisions.py` to confirm near-miss queries route cleanly without stealing triggers from sibling skills.
2. **3-Tier Progressive Disclosure & Antigravity Budget (`agentskills.io` Standard)**:
   - **Layer 1 (Discovery Frontmatter)**: Crisp `name` (<= 64 chars), SemVer `version`, and single-line `description` strictly `<= 160` chars (`"Use when ..."` + concise negative trigger `; not <lookalike>` for sibling skills) to fit safely under Antigravity's `20,000`-token shared customization budget without largest-first eviction.
   - **Layer 2 (Instruction Body)**: Dense rules, checklists, and failure modes kept strictly `< 200` lines and `< 20,000` bytes (under Antigravity's `24,000`-byte preloaded cap and `800`-line / `46,080`-byte read ceiling).
   - **Layer 3 (On-Demand Detail)**: Move deep specs, examples, and pure-stdlib CLI verifiers into one-level-deep `references/`, `examples/`, and `scripts/` (**black-box rule**: instruct agents to run `--help` first instead of reading full script source).
3. **Pure-Stdlib & Zero AST / Lethal Trifecta Violations**:
   - Companion helper scripts MUST run offline using safe Python stdlib modules (`argparse`, `hashlib`, `hmac`, `json`, `math`, `pathlib`, `re`, `sys`) with `--self-test` coverage and zero `eval`, `exec`, `compile`, or unapproved network calls.
4. **Cross-Harness Portability & Contract Readiness**:
   - Keep `allowed-tools` aligned with owning role `action-boundaries.yaml`; audit candidate bundles via `python core/scripts/` validators and `scripts/audit_skill_readiness.py` (`<skill_dir>`).

## Suggested Process

1. **Confirm Ownership & Boundaries**: Verify no existing skill overlaps cleanly in `core/skills/README.md`; choose Primary and Supporting role owners.
2. **Capture RED Pressure Rationalizations**: Define realistic time-urgency/authority/partial-signal traps before drafting prose.
3. **Scaffold Trinity Directory (`SKILL.md` + `references/` + `examples/` + `scripts/`)**: Author compact `< 200`-line spec, deterministic `--self-test` CLI, and worked example.
4. **Verify Readiness, AST Safety & Routing**: Run `audit_skill_readiness.py`, `validate-all.py`, and `validate-routing-collisions.py` before committing.

## Output Contracts

When finalizing a new or refactored skill package for pack inclusion, emit:

- **`contracts/schemas/validation-result.json`** — Readiness audit (`audit_skill_readiness.py`), line/byte budget checks, routing collision pass status, and AST cleanliness proof.

## Checklist

- [ ] Red-Green-Refactor pressure scenario documented and targeted by `## Red Flags`
- [ ] `SKILL.md` frontmatter contains valid `name`, SemVer `version`, `"Use when"` trigger clause, and safe `allowed-tools`
- [ ] `SKILL.md` stays strictly `< 200` lines and `< 20 KB`; heavy detail pushed to `references/` and `examples/`
- [ ] Companion `scripts/` Python helpers (e.g. `scripts/audit_skill_readiness.py`) pass `--self-test` using safe stdlib with zero AST hazards
- [ ] Owning role toolbox, `core/skills/README.md`, aliases, and generated indexes updated and verified

## Red Flags


- **Put every example and reference table directly inside SKILL.md** — Keep `SKILL.md` under 200 lines and 20 KB; move deep tables to one-level `references/`
- **Skip the pressure scenario and write instructions from memory** — Capture concrete failure rationalizations (RED) first so every rule in `## Red Flags` closes a real loophole
- **Write a quick helper script using subprocess or eval** — Use pure stdlib logic only so `validate-skill-security.py` reports zero AST/Lethal Trifecta violations, and expose `--help` black-box CLI usage
- **Adding a few extra trigger keywords won't hurt sibling skills** — Keep descriptions `<= 160` chars with explicit negative triggers and run `validate-routing-collisions.py`


## Common Rationalizations


| Rationalization Thought | Reality |
|---|---|
| "Put every example and reference table directly inside SKILL.md." | Keep `SKILL.md` under 200 lines; offload long tables and examples to `references/` and `examples/`. |
| "Skip the pressure scenario and write instructions from memory." | Capture concrete failure rationalizations (RED) first so every rule in `## Red Flags` closes a real loophole. |
| "Write a quick helper script using subprocess or eval." | Use pure stdlib logic only so `validate-skill-security.py` reports zero AST/Lethal Trifecta violations. |
| "Adding a few extra trigger keywords won't hurt sibling skills." | Run `validate-routing-collisions.py` to keep pairwise description similarity `< 0.72` and near-miss recall high. |


## Failure Modes

- **Bloat & Context Pollution**: Oversized `SKILL.md` (>200 lines) consumes Layer 2 budget. *Mitigation*: move reference depth into `references/`.
- **Routing Collision Drift**: Generic trigger phrasing hijacks unrelated prompts. *Mitigation*: enforce `validate-routing-collisions.py` on tune/holdout splits.
- **Shadow Security Hazard**: Helper scripts invoke `eval`/`subprocess` or network clients. *Mitigation*: pass `audit_skill_readiness.py` and `validate-skill-security.py`.

## Security Guardrails (OWASP ASI)

- **ASI01 Goal Hijack**: Keep trigger scopes specific so untrusted docs or queries cannot hijack privileged skills unexpectedly.
- **ASI04 Supply Chain**: Pin local pure-stdlib verifiers; reject third-party dynamic package fetches inside skill scripts.
- **AST08–AST10 Skill Hardening**: Prohibit writes to `MEMORY`, `AGENTS.md`, or policy files and keep `allowed-tools` within owner least-privilege bounds.

## Related Skills

- **agent-evaluation**: Benchmark trigger accuracy and blind A/B skill lift (`score_blind_bakeoff.py`).
- **agent-quality-gate**: Enforce Prove-It post-edit checks before publishing skills.
- **configure-agent-skills**: Expose skills via web discovery endpoints (`/.well-known/`).
- Companion detail: `references/skill-tdd-and-agentskills-spec.md` · `examples/new-skill-red-green-checklist.md`

Last updated: 2026-11-29
