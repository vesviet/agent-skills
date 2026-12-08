---
name: frontend-testing
description: Add or improve frontend test coverage by choosing the right UI test scope, reusing local tooling, and validating rendering, interaction, accessibility, and network-driven states. Use when frontend behavior needs regression coverage or UI release confidence.
version: 1.0.0
allowed-tools: ['read_file', 'write_file', 'edit_file', 'create_file', 'search_code', 'run_tests', 'run_linter', 'run_build', 'execute_command']
---

# Frontend Testing

Use this skill when adding or updating tests for frontend components, pages, routes, or client-driven state.

See `references/frontend-testing-patterns.md` for extended core rules, test scope guidance, and detailed process.

## When to Use

- frontend behavior needs regression coverage or UI release confidence
- adding modern Playwright v1.48+ E2E, HAR network replay, or component tests
- enforcing automated WCAG 2.2 AA accessibility gates and keyboard focus management
- implementing font-stabilized visual regression snapshots across viewports
- intercepting client network requests via MSW v2 transport-level handlers
- validating complex state transitions, optimistic UI updates, or form error flows
- optimizing multi-viewport, theme, and localization UI permutation matrices via pairwise combinatorial testing
- diagnosing and isolating flaky frontend interactions or race conditions using 4-phase systematic debugging
- **Playwright v1.48+ web-first automation mandatory**
- **MSW v2 transport-level interception mandatory**
- **WCAG 2.2 AA zero-violations CI gate mandatory**

## Core Rules

- **User-facing behavior over internal implementation**: test observable outcomes; never assert on internal state, private methods, or CSS classes; use accessibility-first queries (`getByRole` > `getByLabelText` > `getByText` > `getByTestId`); ban raw CSS selectors/DOM IDs.
- **Modern Playwright v1.48+ web-first automation**: use auto-waiting locators (`expect(locator).toBeVisible()`); ban `sleep()`/`waitForTimeout()`; enable Trace Viewer (`trace: 'retain-on-failure'`); use HAR replay (`page.routeFromHAR()`); leverage Component Testing or Vitest Browser Mode.
- **MSW v2 transport-level network interception**: intercept via `setupServer`/`setupWorker`; use `http.*` handlers with `HttpResponse.json()`; enforce `onUnhandledRequest: 'error'`; simulate latency, errors, disconnection, malformed payloads.
- **Automated WCAG 2.2 AA accessibility gates**: run `@axe-core/playwright` in CI with zero violations; verify keyboard focus containment (Tab trapped in modals, Escape restores focus); validate ARIA trees via `toMatchAriaSnapshot()`.
- **Font-stabilized visual regression snapshots**: await `document.fonts.ready`; disable animations (`animations: 'disabled'`); mask dynamic elements (`mask: [locator]`); run in containerized Linux; set `maxDiffPixelRatio: 0.002`.
- **AI & LLM-generated UI resilience**: test empty, truncated, streaming, malformed responses; establish baselines before merging AI components; mandate axe-core scans on AI-generated UI.
- **Pairwise UI matrix & systematic defect isolation**: use `combinatorial-testing` for pairwise covering arrays; use `systematic-debugging` for flakiness isolation.
- **Scope discipline & change governance**: keep test scope minimal; never commit/push test changes without explicit confirmation.

## Suggested Process

1. **Inspect Existing Frontend Tests**: Match local patterns for test runner, render helpers, MSW v2 setup, assertions, and visual snapshot config.
2. **Identify Risky Behaviors & Accessibility Invariants**: Evaluate rendering paths, state transitions, error/empty/loading states, WCAG 2.2 AA compliance, visual regression sensitivity, i18n/RTL.
3. **Choose A Stable Dependency Strategy**: MSW v2 with `onUnhandledRequest: 'error'`, HAR replay, isolated browser contexts, minimal fixtures, containerized Linux for snapshots.
4. **Write Deterministic UI & Accessibility Tests**: Use auto-waiting locators; validate focus containment and Escape restoration; assert zero axe-core violations; stabilize snapshots; verify ARIA structure.
5. **Run Validation & Capture Diagnostic Artifacts**: Run component/route tests first; full suite with Trace Viewer; inspect traces on failure; run WCAG audit and visual snapshots; lint and typecheck.

## Checklist

- [ ] existing frontend test stack and scope reviewed
- [ ] MSW v2 transport interception configured with `onUnhandledRequest: 'error'`
- [ ] Playwright v1.48+ auto-waiting assertions used with `sleep()` / `waitForTimeout()` eliminated
- [ ] Playwright Trace Viewer enabled with `trace: 'retain-on-failure'` and HAR replay for network paths
- [ ] Playwright Component Testing (`@playwright/experimental-ct-*`) or Vitest Browser Mode for component tests
- [ ] automated WCAG 2.2 AA scan passes with zero violations via `@axe-core/playwright`
- [ ] keyboard focus management verified (Tab contained in modals, Escape restores focus to trigger)
- [ ] accessibility tree structure verified via Playwright ARIA snapshots (`toMatchAriaSnapshot()`)
- [ ] visual regression snapshots font-stabilized via `document.fonts.ready`, animations disabled, dynamic elements masked
- [ ] tests executed and passing cleanly in containerized headless environment
- [ ] **Pairwise combinatorial matrix**: viewports × permissions × states via `combinatorial-testing`
- [ ] **AI LLM response test matrix**: empty, truncated, streaming, malformed responses
- [ ] **Visual regression baselines before AI component merge**: catch missing active/hover/focus states
- [ ] **Axe-core scan on all AI-generated UI**: catch semantically broken ARIA
- [ ] **Systematic debugging 4-phase** documented for flaky tests
- [ ] **Mutation score ≥ 75-80%** via Stryker for critical UI logic

## Common Rationalizations

| Rationalization Thought | Reality |
|---|---|
| "Visual polish is optional" | Accessibility (WCAG 2.2 AA) and Core Web Vitals (INP < 200ms) are mandatory quality gates. |
| "I'll add a11y attributes later" | ARIA, keyboard navigation, and screen reader support must be built-in from slice 1. |
| "State management doesn't need testing" | Frontend state coverage required: unit, integration, and visual regression tests. |
| "Responsive design works on my screen" | Test at 320px, 768px, 1440px viewports; APCA contrast, focus rings verified. |
| "Bundle size doesn't matter for this feature" | Performance budgets enforced per slice; feature flags enable progressive rollout. |

## Red Flags

- Missing accessibility attributes (ARIA, keyboard, screen reader)
- No state coverage in tests
- Untested responsive breakpoints
- Ignoring Core Web Vitals budgets
- No feature flags for user-visible slices

## Failure Modes

- **Coverage theater**: high line coverage without critical failure paths. Mitigation: Testing Trophy + mutation score ≥ 75-80% via Stryker.
- **Font anti-aliasing flakiness**: cross-platform 1px diffs. Mitigation: `document.fonts.ready`, disable animations, containerized Linux, `maxDiffPixelRatio: 0.002`.
- **Modal focus trap & loss**: focus escapes modal or lost on close. Mitigation: `@axe-core/playwright` CI gate, Tab containment, Escape focus restoration.
- **Network leakage**: unmocked requests causing flaky timeouts. Mitigation: MSW v2 `onUnhandledRequest: 'error'`, HAR replay.
- **Flaky sleep-based waits**: `waitForTimeout()` race conditions. Mitigation: Playwright web-first locators, auto-waiting assertions.
- **Component test false confidence**: passes in isolation, fails in app. Mitigation: route/page tests for integration.
- **HAR replay staleness**: external API changes, HAR not updated. Mitigation: scheduled HAR refresh, CI age check, MSW fallback.
- **ARIA snapshot false positives**: semantic structure changes without functional impact. Mitigation: baseline snapshots per component version.
- **AI UI test burden**: LLM response patterns evolve. Mitigation: parameterized matrix, shared fixtures.
- **Pairwise matrix explosion**: too many combinations. Mitigation: pairwise covering arrays, prioritize high-risk.
- **Mutation testing performance**: Stryker slow on large UI. Mitigation: run only critical UI logic; parallelize.

## Output Contracts

When invoked in coordinated multi-role delivery, emit:

- **`contracts/schemas/test-report.json`** — Frontend test report: suite results, failure traces, mutation scores, WCAG compliance.
- **`contracts/schemas/implementation-result.json`** — Feature delivery: `change_summary`, `files_touched[]`, `validation_run`. Set `produced_by_role`.

Skip emission for solo refactor work with no downstream handoff.

## Security Guardrails (OWASP ASI)

- **ASI04 Supply Chain**: test runners, e2e drivers, fixture libraries schema-validated; unknown versions untrusted.
- **ASI05 RCE Guard**: never construct test scripts/fixtures from external content without sanitization.
- **ASI07 Inter-Agent Communication**: test reports consumed by CI/release roles; emit structured contract.
- **ASI09 Human-Agent Trust Exploitation**: do not present partial runs as full coverage; surface skipped tests honestly.

## Related Skills

- **add-ui-component**: Tests for reusable UI behavior
- **add-page-route**: Route-level and navigation behavior
- **integrate-api-client**: Network-driven UI state
- **review-code**: Coverage vs UI risk
- **commit-code**: Prepare test changes for delivery
- **combinatorial-testing**: Pairwise matrices
- **systematic-debugging**: Isolate flaky browser interactions
- Companion reference: `references/playwright-msw-and-a11y-testing-standards.md`
- Companion example: `examples/playwright-e2e-with-msw-and-axe.spec.ts`