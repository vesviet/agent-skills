# B2B Sport Catalog Overlay

Project-specific conventions for the B2B Sport niche catalog — custom sportswear, athletic uniforms, and performance activewear.

**Depends on:** `overlays/astro-cloudflare`

- **Live:** Cloudflare Pages (sport-catalog workers.dev subdomain)

## 2026 Stack Status

| Component | Current | Target |
|-----------|---------|--------|
| Astro | v5 | **v6/v7** — Content Layer API, direct `env` binding access |
| TailwindCSS | v3 | **v4** — CSS-first, no `tailwind.config.js` |
| Node.js | 18/20 | **22+** (required by Astro 6) |

## Specifics

- Niche catalog site built on Astro + Cloudflare Pages
- Product and category data in `src/data/` (TypeScript or JSON)
- Tailwind v4 + sport/athletic theme overrides (`@theme {}` CSS blocks)
- Contact form via Resend API + Turnstile anti-spam
- Static pages with optional dynamic category routes

## Brand

- Niche: Custom sportswear, athletic uniforms, team jersey OEM
- Audience: Sports clubs, schools, corporate teams, tournament organizers
- Tone: Energetic, performance-focused, professional

## Rules

- `rules/sport-project-rules.md` — Catalog structure, brand positioning, deploy conventions

## Relationship to Other Catalog Overlays

| Overlay | Brand | Niche |
|---------|-------|-------|
| [b2b-factory-catalog](../b2b-factory-catalog/README.md) | B2B Factory Direct | B2B corporate, master brand |
| [b2b-catalog-golf](../b2b-catalog-golf/README.md) | B2B Golf | Golf apparel, resort wear |
| b2b-sport-catalog | B2B Sport | Sportswear, athletic uniforms |
| [obj-configurator](../obj-configurator/README.md) | OBJ 3D | WebGL/WebGPU product configurator |

Last updated: 2026-09-01
