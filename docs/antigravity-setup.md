# Antigravity Setup for Agent Skills

## Quick Start

```bash
# 1. Apply Antigravity rules and A2A templates
mkdir -p .antigravity
cp adapters/antigravity/rules.template.md .antigravity/rules.md
cp adapters/antigravity/a2a-config.template.yaml .antigravity/a2a-config.yaml

# 2. Install skills into Antigravity plugin directory (or run sync script)
python core/scripts/sync-antigravity-plugin.py
python core/scripts/sync-antigravity-plugin.py --check

# Or install a scoped preset via npm CLI:
npx --yes @vesviet/agent-skills@6.0.0 install --target antigravity --preset backend-api
```

## Detailed Steps

1. **Two-Tier JIT Discovery**
   - Tier 1 metadata is indexed in `adapters/antigravity/INDEX_TIER1.json` (`< 5 KB` startup slices) and regenerated with `python core/scripts/generate-tier1-index.py`.
   - Role-skill routing maps live in `adapters/antigravity/role-skill-index.json` (regenerated via `python core/scripts/generate-index.py`).
2. **A2A 1.0 Registry & Agent Cards**
   - Run `python core/scripts/generate-a2a-registry.py` to refresh `core/a2a/.well-known/agent-registry.json`, `core/a2a/.well-known/agent-card.json`, and the 40 cards under `core/a2a/registry/*.agent-card.json`.
3. **Adapter Reference**
   - Full Antigravity adapter specification: `adapters/antigravity/ANTIGRAVITY.md`.
   - Policy governance: `.antigravity/rules.md` + `core/policies/action-boundaries.yaml`, `data-classification.yaml`, `mcp-tool-map.yaml`.

## Verification

```bash
python core/scripts/validate-discovery-manifests.py
python core/scripts/validate-a2a-compliance.py
python core/scripts/validate-agent-cards.py
```
