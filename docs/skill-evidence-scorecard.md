# Skill Evidence Scorecard (`v6.3.0`)

This scorecard tracks empirical grounding, test harness coverage, and runtime necessity across the **199 skills** (`185` core + `14` overlay) shipped in `@vesviet/agent-skills`.

## Evaluation Methodology

Every skill is scored across four verifiable evidence dimensions:

| Grade | Criteria | Enforcement |
| --- | --- | --- |
| **A (Verified Runtime / Contract)** | Backed by deterministic validator, script `--self-test`, JSON schema contract, or automated regression test | Mandatory for core security, A2A, delivery, and policy skills |
| **B (Workflow-Bound Reference)** | Actively referenced by >= 1 role definition, workflow checklist, or harness preset with valid routing triggers | Audited via `validate-routing-collisions.py` and `validate-indexes.py` |
| **C (Overlay / Domain Specialized)** | Repo-scoped domain skill residing under `overlays/<pack>/skills/` or domain-specific pack | Validated on structural schema, AST hygiene (`<200` lines), and zero routing collisions |
| **Cut Candidate** | Zero role references, redundant scope, or zero invocation signal over consecutive release cycles | Tracked in [`cut-skills.md`](cut-skills.md) for consolidation or archival |

## Summary Coverage Snapshot

- **Total Catalog**: `199` skills (`185` core + `14` overlay), `40` roles, `29` workflows, `63` JSON contract schemas.
- **Automated Gate Coverage**: `100%` of skills are checked on every CI run by:
  - `validate-skills.py` (frontmatter metadata, schema validity & SemVer)
  - `validate-skill-sections.py` (progressive disclosure `<200` lines ceiling & governance sections)
  - `validate-skill-security.py` (OWASP AST01-AST10 static AST hygiene)
  - `validate-routing-collisions.py` (trigger uniqueness across all 199 skills)
- **Lean Onboarding Tiers**:
  - `--preset core-10` loads **10** highest-leverage skills (`5%` of catalog, covers spec -> plan -> test -> debug -> review -> security -> docs -> ship).
  - `--preset frontier-minimal` loads **5** core guardrail skills (`2.5%` of catalog) for high-autonomy frontier models.
