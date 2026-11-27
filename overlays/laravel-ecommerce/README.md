# Laravel E-Commerce Overlay

Project-specific conventions for the Laravel 13 e-commerce platform (~20 SKUs).

**Depends on:** `overlays/laravel-filament` (generic Laravel 13 + Filament v4 + Livewire 3 rules)

⚠️ **2026 Migration Status**: Upgrading from Laravel 11 → 13 and Filament v3 → v4.
- Laravel 12 bug fix support ended Aug 13, 2026 — Laravel 13 migration required.
- Filament v4 introduces unified `Schema` API — update all Resources.

This overlay adds only what is unique to this project:

- `rules/elomus-design-system.md` — Elomus Theme UI/UX: Deep Navy + Teal palette, Outfit font, product card hover effects, Slide-out Cart, Accordion PDP, VietQR, Mobile Sticky CTA
- `rules/laravel-ecommerce-rules.md` — Project-specific conventions: Vietnamese slugs, specific models, cPanel deploy, queue config
- `skills/develop-laravel-ecommerce-feature/` — Feature development skill with this project's exact file map and patterns

Compose with `core` + `overlays/laravel-filament`, not standalone.

Last updated: 2026-09-01
