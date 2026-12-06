# Accessibility Checklist

WCAG 2.2 AA compliance — keyboard, screen readers, ARIA, testing tools.

## WCAG 2.2 AA Requirements (Non-Negotiable)

### Perceivable
- [ ] **1.1.1** Non-text content: alt text for images, transcripts for audio/video
- [ ] **1.3.1** Info & relationships: semantic HTML (headings, lists, tables, landmarks)
- [ ] **1.4.3** Contrast (Minimum): 4.5:1 text, 3:1 large text/UI components (APCA preferred)
- [ ] **1.4.4** Resize text: 200% zoom without loss of content/function
- [ ] **1.4.11** Non-text contrast: 3:1 for UI components, graphical objects
- [ ] **1.4.12** Text spacing: no loss of content with user spacing overrides

### Operable
- [ ] **2.1.1** Keyboard: all functionality operable via keyboard
- [ ] **2.1.2** No keyboard trap: focus movable away from all components
- [ ] **2.4.3** Focus order: logical tab sequence matching visual layout
- [ ] **2.4.7** Focus visible: clear focus indicator (min 2px, 3:1 contrast)
- [ ] **2.5.8** Target size (Minimum): 24×24 CSS pixels (AAA: 44×44)
- [ ] **2.4.13** Focus appearance (AA): 2px solid, 3:1 contrast, not obscured

### Understandable
- [ ] **3.1.1** Language of page: `lang` attribute on `<html>`
- [ ] **3.2.1** On focus: no unexpected context change
- [ ] **3.2.2** On input: no unexpected context change
- [ ] **3.3.2** Labels/instructions: visible labels for all inputs

### Robust
- [ ] **4.1.2** Name, role, value: standard HTML controls or proper ARIA
- [ ] **4.1.3** Status messages: announced via `aria-live`/`role="status"`

## ARIA Patterns (Use Native HTML First)

```html
<!-- Button -->
<button aria-pressed="false">Toggle</button>

<!-- Dialog -->
<div role="dialog" aria-modal="true" aria-labelledby="title">
  <h2 id="title">Confirm</h2>
  <button>Close</button>
</div>

<!-- Tabs -->
<div role="tablist">
  <button role="tab" aria-selected="true" aria-controls="panel1">Tab 1</button>
  <button role="tab" aria-selected="false" aria-controls="panel2">Tab 2</button>
</div>
<div role="tabpanel" id="panel1" aria-labelledby="tab1">...</div>

<!-- Live Region -->
<div aria-live="polite" aria-atomic="true">Saved successfully</div>
```

## Keyboard Navigation

- **Tab** / **Shift+Tab**: Move focus forward/backward
- **Enter** / **Space**: Activate buttons, links, toggles
- **Arrow keys**: Navigate within composite widgets (tabs, menus, grids)
- **Escape**: Close dialogs, menus, cancel actions
- **Home/End**: First/last item in list/grid
- **Skip link**: `<a href="#main" class="skip-link">Skip to main content</a>`

## Screen Reader Testing

| Tool | Platform | Command |
|------|----------|---------|
| NVDA | Windows | Free download |
| JAWS | Windows | Commercial |
| VoiceOver | macOS/iOS | `Cmd+F5` |
| TalkBack | Android | Settings → Accessibility |
| Orca | Linux | `orca` |

## Automated Testing

```bash
# axe-core (CLI)
npx @axe-core/cli https://example.com

# Playwright + axe
npm test -- --grep "a11y"

# Lighthouse a11y score
npx lhci autorun --collect.settings.axeVersion=4.8.0
```

```typescript
// tests/a11y.spec.ts (Playwright)
import { test, expect } from "@playwright/test";
import AxeBuilder from "@axe-core/playwright";

test("homepage passes a11y audit", async ({ page }) => {
  await page.goto("/");
  const results = await new AxeBuilder({ page }).analyze();
  expect(results.violations).toEqual([]);
});
```

## Focus Management

- [ ] Focus trapped in modals/drawers
- [ ] Focus returns to trigger on close
- [ ] Skip links for repeated navigation
- [ ] Focus indicator: `outline: 2px solid #0066cc; outline-offset: 2px;`
- [ ] Never `outline: none` without visible alternative

## Color & Contrast

- [ ] APCA contrast calculator (not just WCAG 2.x)
- [ ] No color-only information (use icons, patterns, text)
- [ ] High contrast mode tested (Windows HCM, macOS Increase Contrast)
- [ ] `prefers-color-scheme` respected

## Responsive & Zoom

- [ ] 320px width without horizontal scroll
- [ ] 200% browser zoom functional
- [ ] 400% text-only zoom (Firefox) functional
- [ ] Touch targets ≥ 24×24px (48×48px preferred)

## Related
- `references/definition-of-done.md` — quality gates
- `references/performance-checklist.md` — a11y impacts performance
- `core/skills/foundation/accessibility-review/SKILL.md` — formal audit skill
- `core/workflows/accessibility-engineering.md` — WCAG 2.2 AA workflow