# Blind A/B Skill Bake-Off & Statistical Protocol

1. **Freeze Protocol Before `init`**: Hash the protocol specification before starting arm runs. Any post-start rule modification downgrades the run to **exploratory** and must be logged under explicit amendments.
2. **Symmetric Order-Swapped Judging (`A/B` and `B/A`)**:
   - Every brief pair is judged twice by a blinded model with positions swapped.
   - A pair counts as **decisive** for `skill-on` or `skill-off` ONLY when both orders pick the same arm. Opposite picks are recorded as **position flips** and excluded from decisive wins.
3. **Mandatory Judge Calibration Controls**:
   - **Planted Control**: One intact artifact vs. an intentionally degraded counterpart; judge must pick the intact artifact in both orders.
   - **Identical Control**: Duplicate copies of one artifact; judge must decline to declare a winner in both orders.
   - Failing either control voids the `"ahead"` verdict (`verdict = "not shown"`).
4. **Leak Scanning & Receipt Verification**:
   - Scan both source files and rendered DOM text for identifying tokens (`skill-on`, `arm-1`, `unreviewed`, `mockup`, skill slugs). Pairs carrying leaked markers are set aside from confirmatory sign-test counts, while raw and filtered counts are both reported.
   - Verify execution receipts so swapped/downgraded runner models cannot silently skew an arm.
5. **Exact Two-Sided Sign Test (`p < 0.05`, `decisive >= 6`)**:
   - Under $H_0: p = 0.5$, $p\text{-value} = 2 \sum_{i=\max(k, n-k)}^{n} \binom{n}{i} 0.5^n$ (capped at `1.0`), reported alongside Wilson 95% confidence intervals.
   - With $n = 5$ even a `5–0` sweep yields $2 \times 0.5^5 = 0.0625 > 0.05$, so at least **6 decisive pairs** are mathematically required.
