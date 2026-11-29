# Adversarial Solo Self-Challenge Protocol

When running in single-model / single-chat mode without an independent second-model reviewer, self-review fails silently through confirmation bias unless forced into adversarial structure.

## Nine Mandatory Rules

1. **Freeze Artifact Before Review**: Commit or lock the target diff before writing suspicions so code never moves underneath the review.
2. **Adopt a Hostile Seat (`Seat: <role>`)**: State an explicit external persona (`staff engineer paged at 03:00`, `adversarial QA paid per bug`, `skeptical first-time mobile user`). Never reuse the same seat twice in a row.
3. **Read Cold Like a Stranger**: Evaluate the diff, tests, screenshots, and ledger directly — never rely on prior turn rationales or commit prose.
4. **Suspect Before Testing (`S1..S5+`)**: Write at least **five** falsifiable bug hypotheses before running checks.
5. **Attach Empirical Proof Per Suspicion**: Every suspicion MUST end with `Proof:` (command + observed output, `file:line`, screenshot path, or commit SHA) and `Result: holds | broken`.
6. **Findings Before Fixes**: Record all severities (`blocker`, `major`, `minor`, `nit`) before editing code.
7. **Steelman Rejections (1/3 Audit Rule)**: Before rejecting any finding, write the strongest argument why the finding could be right, then defeat it with concrete command/code evidence. Re-audit all rejections whenever `rejected / total > 1/3`.
8. **Clean Result Is Suspect (`## Recheck`)**: If all initial suspicions `holds` (0 broken), write what a failure would have looked like and execute a `## Recheck` (`R1..R3`) from a **different seat** using harsher edge inputs.
9. **Deterministic Audit**: Validate the challenge record via `python core/skills/repo-ops/review-code/scripts/audit_solo_challenge.py <challenge.json>`.
