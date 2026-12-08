# Design UX Flow — 2026 Agentic UX & Domain Patterns

Extended reference for [`../SKILL.md`](../SKILL.md).

## 2026 Agent UX & Dual-Audience Operability

- **Agent Progress & Interrupts**: pair background agent tasks with explicit confirmation screens, persistent elapsed-time/sub-task progress, and pause/edit/stop recovery states.
- **Agents-as-Users**: declare semantic labels, ARIA roles, WebMCP entry points (`agent_operability.agent_entry_points` in `ux-flow-spec.json`), idempotency keys, and approval/undo gates.
- **Figma Variable Edge-Case Prototyping & Progressive Disclosure**: simulate long strings, empty states, and errors via variables; hide advanced settings behind contextual secondary controls.

## Domain Archetypes & Dual-Mode Governance

- Select Domain Archetype from `core/roles/references/ui-ux-designer-anti-slop-standards.md` and calibrate `DESIGN_VARIANCE`, `MOTION_INTENSITY`, `VISUAL_DENSITY`.
- **Mode A (In-App UI)**: navigation topology, URL-persisted state, Undo/Named/Typed destructive confirmation tiers, `tabular-nums` grids.
- **Mode B (Landing/Showcase)**: viewport-contained hero (`min-h-[100dvh]`, `<= 2`-line headline, `<= 20`-word subtext, `pt-24` max), `<= 1` eyebrow per 3 sections, `>= 4` layout families per 8 sections.
