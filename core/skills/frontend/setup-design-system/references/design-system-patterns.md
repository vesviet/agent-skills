# Setup Design System - Extended Patterns & Procedures

> Companion reference for `core/skills/frontend/setup-design-system/SKILL.md`

## Extended Failure Modes

- **Hardcoded values in components**: a component bypasses the design tokens with raw hex or magic numbers. Mitigation: enforce token usage via lint rules (`eslint-plugin-tailwindcss`, Stylelint, or `@design-tokens/eslint-plugin`); reject components that fail the lint.
- **Mixed styling paradigms**: utility-first and CSS-in-JS coexist without a clear boundary. Mitigation: enforce a unified approach; reject mixed paradigms.
- **Token names implementation-specific**: tokens use names like `light-blue` instead of functional names like `primary-500`. Mitigation: enforce functional naming; reject implementation-specific names.
- **No contrast check**: a color token pair fails WCAG AA contrast. Mitigation: run a WCAG contrast check on all color token pairs; fail tokens below 4.5:1 text or 3:1 UI controls.
- **AI component without conformance check**: an AI-generated component is merged without the token conformance check. Mitigation: require the GenUI review checklist in CONTRIBUTING.md; reject components without the review.
- **Visual regression baseline missing**: AI-generated components land without a visual baseline. Mitigation: require Chromatic or Percy baseline; reject merges without a passing baseline.
- **Accessibility addon skipped**: the Storybook a11y addon is disabled. Mitigation: require the a11y addon in the Storybook config; fail stories with missing ARIA.
- **CSS leakage**: a component's styles leak into global scope. Mitigation: enforce per-component style namespace; reject unscoped global selectors.
- **Tailwind v4 migration incomplete**: `tailwind.config.js` still referenced. Mitigation: codemod to `@theme` in CSS; lint rule banning `tailwind.config.js` imports.
- **OKLCH contrast failure**: token pair fails WCAG AA. Mitigation: automated contrast check in token pipeline; fail tokens below 4.5:1/3:1.
- **Manual `dark:` override leakage**: component uses `dark:bg-*`. Mitigation: lint rule banning `dark:` utilities on core surfaces; require semantic token mapping.
- **DTCG export missing**: tokens not portable to Figma/AI. Mitigation: CI step exporting DTCG JSON; verify import in Figma Variables.
- **AI component merged without governance**: token violation, missing ARIA, CSS pollution. Mitigation: GenUI CI pipeline mandatory; reject without all gates passing.
- **Storybook a11y addon disabled**: stories missing ARIA. Mitigation: require a11y addon in Storybook config; fail stories with missing ARIA.
- **Visual regression baseline missing**: AI component lands without baseline. Mitigation: require Chromatic/Percy baseline; reject merges without passing baseline.
- **CSS leakage**: component styles leak to global scope. Mitigation: per-component style namespace; reject unscoped global selectors.
- **Black-box NPM UI bundle**: component from opaque package. Mitigation: require source ownership under `src/components/ui/`; reject uncustomizable bundles.

## Output Format Reference

```markdown
## Design System Setup — <Project Name>

Token format: [CSS variables / Tailwind @theme / DTCG JSON / styled-components]
Styling framework: [Tailwind / CSS Modules / CSS-in-JS / Sass]
Component library: [Radix / Headless UI / custom / none]
Documentation: [Storybook / none]

### Token Architecture
- Color: <naming convention and scale>
- Spacing: <scale>
- Typography: <scale>

### Linting Gates
- [ ] Token-enforcement lint rule configured
- [ ] Stylelint or eslint-plugin-tailwindcss active
- [ ] WCAG contrast check passing for all color token pairs

### AI Governance
- [ ] GenUI token conformance check defined
- [ ] AI-generated component review checklist added to CONTRIBUTING.md
- [ ] Storybook a11y + visual regression CI gate active

### Residual Decisions
- <any token or framework choice deferred>
```

## Anti-Patterns To Reject

- hardcoding hex values in components instead of consuming design tokens
- polluting component markup with manual `dark:` utility overrides instead of semantic CSS variable mapping
- mixing utility-first and CSS-in-JS styling without explicit boundary rules
- accepting AI-generated components without verifying token conformance and accessibility
- skipping visual regression baseline — AI-generated components frequently have missing states
- defining tokens with implementation-specific names (`light-blue`) instead of functional names (`primary-500`)

## Related

- `core/skills/frontend/add-ui-component/SKILL.md` — Add or evolve a reusable UI component using the design system established by this skill.
- `core/skills/frontend/frontend-testing/SKILL.md` — Add visual regression or interaction tests for the design system primitives.
- `core/skills/frontend/accessibility-review/SKILL.md` — Audit the foundational primitives to ensure they meet WCAG criteria.
- `core/skills/frontend/design-review/SKILL.md` — Validate design token choices against brand guidelines and user needs before implementation.
- Companion reference: `references/tailwind-v4-oklch-and-dtcg-tokens.md`
- Companion example: `examples/tailwind-v4-theme-and-dtcg-tokens.css`