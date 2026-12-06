# Frontend Testing - Extended Patterns & Procedures

> Companion reference for `core/skills/frontend/frontend-testing/SKILL.md`

## Extended Core Rules Reference

### User-facing behavior over internal implementation
- Test observable user outcomes; never assert on internal component state, private methods, or CSS classes
- Use accessibility-first query priority: `getByRole` > `getByLabelText` > `getByText` > `getByTestId`
- Ban querying by raw CSS selectors or DOM IDs unless targeting third-party uninstrumented embeds

### Modern Playwright v1.48+ web-first automation
- Make async assertions deterministic with auto-waiting locators (`expect(locator).toBeVisible()`, `expect(locator).toBeEnabled()`)
- Strictly ban arbitrary delays (`sleep()`, `page.waitForTimeout()`); wait for explicit UI state or network idle predicates
- Configure Trace Viewer to capture diagnostics on failure (`trace: 'retain-on-failure'`) along with console logs and network traffic
- Record and replay deterministic network interactions via HAR (`page.routeFromHAR()`) for external third-party API stability
- Leverage Playwright Component Testing (`@playwright/experimental-ct-*`) or Vitest Browser Mode for real DOM rendering without full browser stack overhead

### MSW v2 transport-level network interception
- Intercept network requests via MSW v2 (`setupServer` for Node/Vitest, `setupWorker` for browser dev/Playwright)
- Author handlers with standard fetch `http.*` methods and typed `HttpResponse.json()`
- Enforce `onUnhandledRequest: 'error'` to catch unmocked requests and prevent silent leakage to live backends
- Simulate realistic network variations: latency injection, HTTP 4xx/5xx errors, network disconnection, and malformed payloads

### Automated WCAG 2.2 AA accessibility gates
- Run `@axe-core/playwright` (`AxeBuilder.withTags(['wcag2a', 'wcag2aa', 'wcag22aa']).analyze()`) in CI with zero violations
- Verify keyboard focus containment: Tab cycling must be trapped within modal dialogs, flyouts, and drawers while open
- Verify focus restoration: pressing Escape must dismiss the overlay and restore keyboard focus to the triggering element
- Validate accessibility trees and semantic landmarks using Playwright ARIA snapshots (`expect(locator).toMatchAriaSnapshot()`)

### Font-stabilized visual regression snapshots
- Await web font readiness before capturing screenshots (`await page.evaluate(() => document.fonts.ready)`)
- Suppress CSS animations, transitions, and blinking text carets (`animations: 'disabled'`)
- Mask volatile or dynamic elements (timestamps, random avatars, counters) using `mask: [locator]`
- Execute snapshot suites inside containerized headless Linux environments (Docker) to eliminate cross-OS rasterization diffs
- Configure tight pixel difference tolerances (`maxDiffPixelRatio: 0.002`) to catch genuine visual defects while ignoring subpixel jitter

### AI & LLM-generated UI component resilience
- Test empty, truncated, streaming, and malformed LLM responses explicitly; never assume well-formed model output
- Establish visual regression baselines before merging AI-generated components to catch missing active/hover/focus states
- Mandate automated axe-core scans on AI-generated UI to catch syntactically valid but semantically broken ARIA attributes

### Pairwise UI matrix & systematic defect isolation
- Use `combinatorial-testing` to generate pairwise covering arrays across viewports, user permissions, and component states
- Use `systematic-debugging` to isolate non-deterministic UI flakiness, race conditions, and state transition errors

## Choose The Right Test Scope (Extended)

### Component Tests
Best for:
- Isolated rendering variants, props validation, and interactive state changes
- Playwright Component Testing (`@playwright/experimental-ct-*`) or Vitest Browser Mode
- Disabled, loading, and error states; a11y-sensitive markup and focus traps
- Validating ARIA states, role attributes, and keyboard focus handling at the unit level
- Rapid feedback during component development without full app bundling

### Page Or Route Tests
Best for:
- Route data loading, navigation guards, and auth session state
- Layout integration, responsive breakpoints, and client-side URL routing transitions
- Mock API contract integration with MSW v2 handlers or recorded HAR replays
- Validating page-level metadata, canonical tags, and breadcrumb hierarchy

### End-To-End Or Journey Tests
Best for:
- High-risk end-to-end user journeys spanning multiple page boundaries
- Cross-browser verification (Chromium, Firefox, WebKit) with Playwright Trace Viewer enabled
- Multi-role interactions (e.g. buyer checkout and admin order review in parallel contexts)
- Critical path release confidence (use sparingly when smaller tests provide sufficient proof)

## Extended Suggested Process

### 1. Inspect Existing Frontend Tests
Match local patterns for:
- Test runner and browser provider (Playwright v1.48+, Vitest browser mode)
- Render helpers, wrapper providers, router mocks, and test fixtures
- Network mocking setup (MSW v2 server/worker handlers and request schemas)
- Assertion libraries, custom matchers, and accessibility assertions
- Visual snapshot configurations and containerized execution parameters

### 2. Identify Risky Behaviors & Accessibility Invariants
At minimum, evaluate:
- Primary rendering paths and interactive state transitions
- Error, empty, loading, timeout, and degraded network states
- Optimistic UI updates, local cache invalidations, and form validation boundaries
- WCAG 2.2 AA compliance: color contrast, keyboard focus traps, Escape key restoration
- Visual regression sensitivity (custom web fonts, transitions, dynamic date/avatar content)
- Internationalization and bidirectional text (RTL/LTR) layout reflows

### 3. Choose A Stable Dependency Strategy
Use the lightest valid approach:
- MSW v2 transport-level handlers with `onUnhandledRequest: 'error'` for deterministic API mocking
- HAR recording and replay (`page.routeFromHAR()`) for external third-party API stability
- Isolated browser contexts per test worker to prevent cookie, session, or local storage leakage
- Minimal deterministic fixture data for component and route state
- Containerized headless browser environment (Docker Linux) for reproducible visual snapshots

### 4. Write Deterministic UI & Accessibility Tests
Keep tests stable by:
- Relying on web-first auto-waiting locators (`toBeVisible()`) instead of arbitrary delays
- Validating modal keyboard focus containment (Tab cycling) and trigger restoration on Escape
- Asserting zero axe-core violations with `@axe-core/playwright` (`AxeBuilder.analyze()`)
- Stabilizing visual snapshots with `document.fonts.ready`, `animations: 'disabled'`, and element masking
- Verifying ARIA structure with Playwright snapshot assertions (`toMatchAriaSnapshot()`)

### 5. Run Validation & Capture Diagnostic Artifacts
Execute:
- Targeted component and route tests first for fast feedback loops
- Full browser suite with Playwright Trace Viewer capturing failure traces (`trace: 'retain-on-failure'`)
- Inspect Playwright Trace Viewer timeline, network panel, and DOM snapshots on failure
- Automated WCAG 2.2 AA accessibility audit and containerized visual snapshot comparisons
- Linter and typecheck before finalizing test deliverables

## Related
- `core/skills/frontend/add-ui-component/SKILL.md` — Tests for reusable UI behavior
- `core/skills/frontend/add-page-route/SKILL.md` — Route-level and navigation behavior
- `core/skills/frontend/integrate-api-client/SKILL.md` — Network-driven UI state
- `core/skills/repo-ops/review-code/SKILL.md` — Coverage vs UI risk
- `core/skills/repo-ops/commit-code/SKILL.md` — Prepare test changes for delivery
- `core/skills/foundation/combinatorial-testing/SKILL.md` — Pairwise matrices
- `core/skills/foundation/systematic-debugging/SKILL.md` — Isolate flaky browser interactions
- Companion reference: `references/playwright-msw-and-a11y-testing-standards.md`
- Companion example: `examples/playwright-e2e-with-msw-and-axe.spec.ts`