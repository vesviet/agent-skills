# Livestream Web Overlay

Project-specific conventions for the web-first live-streaming platform with desktop-priority UX.

**Status:** Active (standalone — no stack overlay dependency)

## Scope

This overlay applies when working on the livestream web front-end. It overrides or extends `core/` defaults for:

- Layout architecture (web-first, no mobile-first bottom-nav patterns)
- UX conventions for desktop livestream interfaces
- Component and navigation patterns optimised for wide-viewport streaming layouts

## Rules

| Rule file | Applies to |
|---|---|
| [livestream-web-ux-conventions.md](rules/livestream-web-ux-conventions.md) | UI/UX Designer, Frontend Developer |

## Activation

Load this overlay when the active repository is `livestream-web` or when the user explicitly references livestream platform UX work. Composed in `packs/livestream-team`.

Last updated: 2026-09-01
