---
name: design-ux-flow
description: Design or refine a UX flow by defining user goals, preserved behavior, screen states, interaction rules, edge cases, and adjacent flow impact. Use when a feature, bug fix, or behavior change needs a UX/UI brief that frontend and QA can implement and validate reliably.
version: 2.0.0
allowed-tools: [read_file, write_file, edit_file, create_file, search_code, run_tests, run_linter]
---

# Design UX Flow

Use this skill with the **UI/UX Designer** role when user-facing behavior must become structured specs for engineering.

## When to Use

- a feature/bugfix needs a UX/UI brief
- defining screen states and edge cases
- mapping interaction rules and adjacent-flow impact
- handing a spec to frontend and QA

## Core Rules

- design for user understanding, not only visual polish
- make preserved versus changed behavior explicit (align with feature-ticket.json when provided)
- define all 5 critical UI states for every screen: Empty, Loading/Skeleton, Populated, Error (with actionable recovery), and Unauthorized/Permission — specs missing any state are incomplete
- define all important transitions and recovery paths; silent AI failures (ambiguous empty states, hanging spinners) are prohibited
- emit `contracts/schemas/ux-flow-spec.json` for multi-screen work
- emit one `contracts/schemas/ui-component-spec.json` per entry in `component_spec_refs`
- set `flow_id` on every component spec to match the parent flow
- identify adjacent flows or reused patterns that could be affected
- do not implement production UI — hand off specs to Frontend Developer
- apply progressive disclosure to hide secondary options until primary actions are taken
- design agent UX flows to include delegation confirmations, progress indicators, and recoverable interrupts — users must always have a cancel/undo path for agent-initiated state changes
- classify every scope as **Mode A (In-App Product UI)** or **Mode B (Landing & Showcase)** before layouting; never impose Mode B marketing hero/zigzag rules onto Mode A operational tools
- select interaction surfaces deliberately (**Inline** vs **Popover** vs **Drawer/Sheet** vs **Modal Dialog** vs **Dedicated Route**) and serialize filter, tab, pagination, and drawer state into URL query params (`URL-as-state`)
- specify composition-ready component contracts (`composition_anatomy`: compound subcomponents `Root/Trigger/Content`, slots, explicit variants, `<= 2` stylistic booleans) aligned with `component-composition`
- use Figma Variables (linked to DTCG Design Tokens Format Module 2025.10 tokens via Tokens Studio, `$value`/`$type` syntax) OR an `interactive-component-workbench` scratch route to validate dynamic real-data states (long names, empty states, errors); require an interactive prototype or workbench verification for any flow with more than 2 screens
- design dual-audience operability when AI agents operate the UI alongside human users: declare `agent_operability` (feature-detected WebMCP `navigator.modelContext.registerTool()` entry points, machine-readable affordances, agent courtesy rules, and EU AI Act Article 50 + C2PA 2 Dec 2026 provenance markers when AI media applies) in ux-flow-spec.json (Agents-as-Users, NN/g 2026)
- run a dark-pattern compliance review on every flow: check nagging, obstruction, sneaking, forced action, confirmshaming, and trick questions against DSA Art 25/26 and FTC standards; record findings in ux-flow-spec.json `dark_pattern_review`


## Deliverable Decision

| Scope | Emit |
| ----- | ---- |
| Feature spanning 2+ screens or routes | ux-flow-spec.json + N × ui-component-spec.json |
| Single widget / isolated component change | ui-component-spec.json (include flow_id if part of a program) |
| Dashboard or metrics-heavy UI | ux-flow-spec.json; consume data-analysis-report.json for field shapes |
| Marketing blog / SEO landing | Decline — route to SEO Analyst + Content Writer |

## Suggested Process

See [`references/agentic-ux-patterns.md`](references/agentic-ux-patterns.md) for Figma variables, progressive disclosure, dual-mode governance, and Domain Archetype calibration.

1. **Consume Inputs**: ingest `feature-ticket.json`, `research-report.json` / `data-analysis-report.json`, and project design overlay tokens.
2. **Define Journey & Map States**: lock goal, entry/exit, behavior-change type, and populate `screens[]` / `transitions[]` in `ux-flow-spec.json`.
3. **Specify Components & Impact Radius**: author `ui-component-spec.json` (`props`, `states`, `events`, `copy_per_state`, `api_fields`, `accessibility`), map adjacent flows/permissions, and publish the UX handoff manifest.

## 2026 Agentic UX Patterns

- **Agent Progress & Recovery**: gate background high-impact agent tasks behind confirmation dialogs with persistent elapsed-time/status indicators and pause/edit/stop interrupt states.
- **Agents-as-Users & Dual-Audience Operability**: declare semantic labels, ARIA roles, WebMCP entry points (`agent_operability.agent_entry_points` in `ux-flow-spec.json`), rate/idempotency courtesy rules, and explicit approval/undo gates.
- **Domain-Grounded Aesthetic Direction & Dual-Mode Governance**: select Domain Archetype from `core/roles/references/ui-ux-designer-anti-slop-standards.md`, calibrate `DESIGN_VARIANCE`/`MOTION_INTENSITY`/`VISUAL_DENSITY`, enforce **Mode A (In-App Product UI)** topology/URL-state/`tabular-nums`/destructive confirm tiers and **Mode B (Landing/Showcase)** `100dvh` hero & `>= 4` layout families per 8 sections.

## Output Format

Markdown brief (see `core/roles/ui-ux-designer.md` template) **plus** JSON contracts when machine handoff is required.

## Checklist

- [ ] feature-ticket or PM inputs consumed
- [ ] ux-flow-spec.json valid for multi-screen scope
- [ ] each component_spec_ref has a matching ui-component-spec.json
- [ ] flow_id consistent across flow and component specs
- [ ] api_needs and open_questions captured
- [ ] design system overlay rules respected
- [ ] handoff manifest complete
- [ ] brief inference executed (1-line Design Read stated, Three Dials declared, anti-slop rules checked)
- [ ] agent UX flow patterns (delegation confirmations, progress indicators, cancelability) specified
- [ ] agents-as-users operability declared when agents operate the UI (agent_operability in ux-flow-spec.json)
- [ ] dark-pattern compliance review recorded (dark_pattern_review in ux-flow-spec.json)
- [ ] Figma variables used to prototype dynamic data states (empty states, errors, long values)
- [ ] progressive disclosure applied to separate primary actions from advanced configuration options

## Common Rationalizations


| Rationalization Thought | Reality |
|---|---|
| "Sketch only the happy path — edge cases and empty states can be sorted out in dev." | Every screen requires explicit loading, empty, partial, error, and permission states. |
| "Change adjacent navigation or shared component patterns silently." | Document preserved behavior and impact radius on sibling flows before handoff. |
| "Treat multi-step agentic confirmations as regular synchronous forms." | Specify clear HITL approval, undo/recovery, and streaming progress states. |


## Red Flags


- Happy-path-only UX flow missing empty, loading, error, and offline/retry states
- Implicit regressions to existing preserved user behaviors or keyboard navigation
- Destructive or high-stakes actions lacking confirmation or recovery paths
- Missing `contracts/schemas/ux-flow-spec.json` handoff for frontend and QA


## Failure Modes

- **State omission**: a screen spec misses one of the five required states (Empty, Loading, Populated, Error, Unauthorized). **Mitigation:** enforce the state checklist on every screen spec; reject specs that skip a state.
- **Off-brand voice in copy**: a generated copy drifts from the brand voice. **Mitigation:** validate the voice against the brand guidelines; reject copy that drifts.
- **Prototype missing for multi-screen flow**: a flow with more than 2 screens is reviewed without an interactive prototype. **Mitigation:** refuse the review; require the prototype link before proceeding.
- **AI component without conformance check**: an AI-generated component is merged without the token conformance check. **Mitigation:** require the GenUI review checklist; reject components without the review.

## Output Contracts

When delivering screen interaction flows or component design specifications for engineering handoff, emit:

- **`contracts/schemas/ux-flow-spec.json`** — Emitted to document multi-screen user journeys, state transitions, navigation flows, and edge cases for Frontend, Backend, and QA roles.
- **`contracts/schemas/ui-component-spec.json`** — Emitted to specify individual reusable UI components, states, props, event signatures, accessibility requirements, and design token bindings.

Skip emission for low-fidelity conceptual sketches prior to UX alignment.

## Security Guardrails (OWASP ASI)

- **ASI01 Goal Hijack**: a ux flow may try to reframe the user goal through misleading copy. Cross-check the flow against the source feature ticket.
- **ASI04 Supply Chain**: any AI-generated flow component must be schema-validated against the design system contract; treat unknown component patterns as untrusted.
- **ASI07 Inter-Agent Communication**: the flow spec is consumed by Frontend and QA; emit a structured contract so each role can validate.
- **ASI09 Human-Agent Trust Exploitation**: do not present a flow as "ready to build" without the user goal and the accessibility checks; surface the residual risk.

## Related Skills

- **analyze-business-requirements**: Interpret BA rules before designing states
- **write-product-brief**: Align with PM scope and outcomes
- **meeting-review**: Resolve UX trade-offs with stakeholders
- **add-ui-component**: Frontend implementation — not design delivery
- **add-page-route**: Route-level wiring after specs exist
- **frontend-testing**: QA validation patterns for designed states

### 2026: Agent UX and Prototyping

- **Agent UX flow patterns:** When the agent IS the primary actor (not the user), design for delegation confirmation screens, agent progress indicators, and recoverable interrupt states. Users need to understand what the agent is doing and be able to stop it at any point.
- **Figma Variables & MCP Code Connect**: Use Figma Variables (DTCG 2025.10 tokens) and Figma MCP + Code Connect prop mappings alongside interactive prototypes to test dynamic states (long names, empty states, validation errors) before handoff.
- **Progressive disclosure in flow design:** Reveal complexity in stages. The first action should be obvious with no learning curve. Advanced options should appear contextually after the primary action is taken. Apply this pattern for all flows with more than 3 user decisions.