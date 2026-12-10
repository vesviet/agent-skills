# Skill Pruning & Consolidation Policy (`cut-skills.md`)

To prevent skill bloat as the catalog evolves, `@vesviet/agent-skills` enforces a deterministic deprecation and consolidation lifecycle alongside [`skill-evidence-scorecard.md`](skill-evidence-scorecard.md).

## 1. Pruning Criteria

A skill is flagged as a **Cut / Merge Candidate** when any two of the following hold across a release cycle:

1. **Zero Trace Activation**: Zero recorded activations in `.agent/traces/` and zero preset memberships outside `full`.
2. **Routing Ambiguity**: Overlap >= 0.70 with an adjacent skill reported by `core/scripts/validate-routing-collisions.py`.
3. **Zero Verification Coupling**: No executable command, checklist gate, or structured output contract (`core/contracts/schemas/`).
4. **Pure Wrapper Redundancy**: Duplicates native IDE tool capabilities without adding domain rules or safety invariants.

## 2. Two-Stage Removal Protocol

- **Stage 1 (Deprecate & Alias)**: Mark `deprecated: true` in `SKILL.md` frontmatter, add migration pointer (`superseded_by: <target-skill>`), and log in `CHANGELOG.md` without breaking existing installers mid-minor release.
- **Stage 2 (Archive & Update Pins)**: Move retired directory to `docs/archived-skills/` or remove at the next major release (`semver` major bump), update `AGENTS.md` / `CLAUDE.md` counts, and regenerate `INDEX.md` + `adapters/antigravity/INDEX_TIER1.json`.

## 3. Current Consolidation Watchlist (`v6.3.0`)

- Legacy preset breadth is preserved for backwards compatibility in `--preset full`, while **new users are routed to `--preset core-10` or `--preset frontier-minimal`** so runtime context stays minimal even when all 199 skills remain installable.
- Candidate overlaps between overlapping documentation/content skills are monitored via `core/scripts/evolve-harness.py analyze` before any removal in the next major release.
