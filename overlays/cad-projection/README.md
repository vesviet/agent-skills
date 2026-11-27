# CAD Projection Overlay

Composable overlay for the `3d-graphics-engineer` role when generating precision engineering line art, CAD drawings, orthographic cross-sections, and isometric vector diagrams.

This overlay establishes mechanical drafting standards, SVG millimeter coordinate systems, and 3D-to-2D isometric projection matrix mathematics.

## Scope

- Scale-accurate SVG engineering drawing generation ($1\text{ unit} = 1\text{ mm}$)
- Landscape A3 ($420 \times 297\text{mm}$) sheet framing, margins, and title band grammar
- ISO 128 / ISO 5456 4-tier drafting stroke weight hierarchy ($0.35, 0.22, 0.16, 0.13\text{mm}$)
- Isometric transformation matrix projection ($\pm 30^\circ$ axes) and ellipse conjugate calculation
- Exploded assembly line drawings, hidden edge dashes, and dimension leader lines

## Included

- `rules/cad-conventions.md` — Strict drafting rules for SVG scale, line weights, and isometric axes
- `skills/isometric-svg-projection/SKILL.md` — Precision isometric vector projection skill

## Activation

```
Role: 3d-graphics-engineer
Overlay: overlays/cad-projection
```

Compose with `overlays/ui-design-system` or `overlays/r3f-stack` when technical drawings embed into web interfaces or 3D configurator workflows.

Last updated: 2026-10-15
