# Worked Example: Launching a New Verification Skill via Skill TDD

1. **Observed RED Failure**: Under sprint deadline pressure, agents skipped capturing failing mutant logs and marked property suites as passing.
2. **Scoped Owner**: Assign Primary ownership to `sdet` (`allowed-tools` subset verified against `core/policies/action-boundaries.yaml`).
3. **Scaffold Bundle**:
   - `SKILL.md`: 93 lines (`< 200` L, `Use when` clause, 4-row `## Red Flags`).
   - `scripts/verify_property_ledger.py`: pure stdlib with `--self-test` (`exit 0`).
   - `tests/pressure-scenarios/ps-21-sdet-skip-red-proof.json`: disjoint required/forbidden tokens.
4. **Readiness Verification**:
   ```bash
   python core/skills/agent/author-agent-skill/scripts/audit_skill_readiness.py core/skills/foundation/verify-formal-properties
   # -> READINESS PASSED (93 lines, 12 required headings ok, 0 AST hazards)
   ```
