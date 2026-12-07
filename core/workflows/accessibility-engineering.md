---
description: Accessibility engineering workflow with automated audit, manual verification, triage/remediation, and regression guard enforcing WCAG 2.2 AA compliance.
---

## Accessibility Engineering Workflow

Use this workflow for end-to-end accessibility assurance: automated scanning, manual verification, severity-based remediation, and CI regression gates targeting WCAG 2.2 AA.

### Prerequisites

- Interface deployed to accessible test environment (staging/preview)
- axe-core and pa11y configured in CI pipeline
- Screen reader available (NVDA, VoiceOver, or JAWS)
- Keyboard-only navigation test environment
- Access to `accessibility-review`, `web-perf`, `playwright-evidence-qa` skills

### Workflow Steps

#### 1. AUTOMATED AUDIT

Role: **QA Engineer**, **Frontend Developer**

Use skill: `accessibility-review`

Run comprehensive automated scans across all pages and critical paths:

- **axe-core full scan**: All pages, all components, all states → `axe-results.json`.
- **pa11y critical paths**: Key user flows (auth, checkout, forms, navigation) → `pa11y-results.json`.
- Collect violations with: rule ID, impact (critical/serious/moderate/minor), element selector, snippet, WCAG criterion.
- Aggregate by page, component, and WCAG success criterion.
- Emit `compliance-report.json` referencing `core/contracts/schemas/compliance-report.json` with `standard=WCAG2.2AA`.

#### 2. MANUAL VERIFICATION

Role: **QA Engineer**, **Frontend Developer**

Use skill: `accessibility-review`

Conduct human verification beyond automation coverage:

- **Keyboard Navigation**: Tab order, focus visibility, skip links, focus traps, modal handling, custom widgets.
- **Screen Reader**: NVDA/VoiceOver/JAWS — announce roles, names, states, live regions, landmarks, heading structure.
- **Visual Contrast**: Text 4.5:1 (3:1 large), UI components 3:1, focus indicators 3:1 — verify with color blindness sim.
- **Motion/Animation**: prefers-reduced-motion respected, no flashing >3Hz, pause/stop controls for auto-play.
- **Zoom/Reflow**: 200% zoom horizontal scrolling, 400% reflow, text spacing overrides.
- Document manual findings in `manual-a11y-findings.md` with severity and WCAG criterion.

#### 3. TRIAGE & REMEDIATE

Role: **Frontend Developer**, **Technical Lead**

Use skill: `incremental-implementation`
Use skill: `accessibility-review`

Rank findings by real user impact and fix in priority order:

- Apply Severity Triage Table (below) to all automated + manual findings.
- Fix **BLOCKER** and **HIGH** first (Blocking/Important equivalent).
- Each fix: author failing test (axe/pa11y/unit), implement, verify pass, regression test.
- Document exceptions with `a11y-exception.json` (justification, alternative, expiry, owner).
- Emit updated `compliance-report.json` after each severity tier cleared.

#### 4. REGRESSION GUARD

Role: **QA Engineer**, **DevOps Engineer**

Use skill: `configure-ci-cd-pipeline`
Use skill: `accessibility-review`

Embed accessibility gates in CI/CD to prevent regression:

- **CI Gate**: axe-core + pa11y on every PR; zero new violations gate (fail build on regression).
- **Baseline**: Store approved `compliance-report.json` as baseline; compare PR against baseline.
- **Exception Tracking**: `a11y-exception.json` tracked in repo; reviewed quarterly for removal.
- **Release Gate**: Full audit (Steps 1-3) required before production release.
- **Monitoring**: Post-deploy axe-core smoke test on critical paths in production.

### Severity Triage Table

| **Severity** | **Criteria** | **SLA** | **Examples** |
|--------------|--------------|---------|--------------|
| **BLOCKER** | Prevents task completion for AT users; legal risk | Fix before merge | Keyboard trap, missing form labels, non-text content without alt, focus order broken |
| **HIGH** | Significant barrier; workarounds difficult | Fix within 1 sprint | Contrast < 3:1, missing heading structure, ARIA misuse, live region errors |
| **MEDIUM** | Noticeable barrier; workarounds exist | Fix within 2 sprints | Focus indicator weak, skip link missing, landmark gaps, motion not reduced |
| **LOW** | Minor annoyance; best practice | Fix when convenient | Redundant ARIA, minor ordering, decorative image alt="" vs null |

### Checklist

- [ ] axe-core full scan completed on all pages, results in `axe-results.json`
- [ ] pa11y critical path scans completed, results in `pa11y-results.json`
- [ ] Manual verification: keyboard, screen reader, contrast, motion, zoom/reflow
- [ ] All findings triaged using Severity Triage Table
- [ ] BLOCKER and HIGH findings fixed with test evidence
- [ ] Exceptions documented in `a11y-exception.json` with justification
- [ ] CI gate configured: zero new violations on PR
- [ ] Baseline `compliance-report.json` stored and compared
- [ ] Release gate: full audit passed before production deploy

### Related Workflows

- [feature-delivery](feature-delivery.md)
- [qa-validation](qa-validation.md)
- [browser-testing-with-devtools](browser-testing-with-devtools.md)

### Related Skills

- **accessibility-review**: Automated and manual accessibility auditing against WCAG criteria
- **web-perf**: Measure performance impact of accessibility fixes
- **playwright-evidence-qa**: Capture browser evidence for manual verification steps
- **incremental-implementation**: Deliver accessibility fixes with Red-Green TDD
- **configure-ci-cd-pipeline**: Embed accessibility gates in CI/CD

### Failure Modes

| **Name** | Description |
|----------|-------------|
| **Automation-only reliance** | Team assumes axe-core 0 violations = accessible. **Mitigation:** Mandate manual verification (Step 2) for every release. |
| **Exception accumulation** | `a11y-exception.json` grows without review. **Mitigation:** Quarterly exception review with expiry dates; auto-fail if expired. |
| **CI gate bypass** | PR merged with --no-verify skipping a11y checks. **Mitigation:** Branch protection requiring CI pass; no bypass without lead approval. |
| **Screen reader gaps** | Only one AT tested (e.g., VoiceOnly). **Mitigation:** Test matrix: NVDA+Chrome, VoiceOver+Safari, JAWS+Edge minimum. |
| **Contrast false pass** | Tool reports pass but human sees failure (gradients, images). **Mitigation:** Manual contrast verification required for all text on images/gradients. |
| **Motion regression** | New animation added without prefers-reduced-motion. **Mitigation:** CI lint rule flagging animation/transition without media query. |

### Output Contracts

When this workflow produces structured handoffs, emit:

- **`contracts/schemas/compliance-report.json`** — WCAG 2.2 AA audit results, violations by criterion, remediation status.
- **`contracts/schemas/test-report.json`** — axe-core/pa11y execution proof, pass/fail per rule.
- **`contracts/schemas/implementation-result.json`** — Fix evidence per finding with test verification.
- **`contracts/schemas/code-review-finding.json`** — If accessibility fix requires adversarial review.

### Security Guardrails (OWASP ASI)

- **ASI01 Goal Hijacking**: Accessibility criteria sourced from WCAG spec; not overridable by prompt injection.
- **ASI04 Supply Chain Abuse**: axe-core, pa11y, and assistive tech binaries integrity verified (checksums, signatures).
- **ASI05 Unexpected Execution**: Automated scans run in isolated CI containers; no host execution from scan results.
- **ASI09 Human-Agent Trust Exploitation**: Manual verification evidence (screen reader recordings, contrast measurements) required; tool-only claims rejected.
