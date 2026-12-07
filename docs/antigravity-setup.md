# Antigravity Setup for Agent Skills

## Quick Start

```bash
# 1. Apply Antigravity rules template
cp adapters/antigravity/rules.template.md .antigravity/rules.md

# 2. Generate A2A registry
python3 core/scripts/generate-a2a-registry.py

# 3. Configure A2A client
export A2A_REGISTRY_URL=http://localhost:8080/.well-known/agent-registry.json
```

## Detailed Steps

1. **Rules Template**
   - Copy `adapters/antigravity/rules.template.md` to `.antigravity/rules.md`
   - Customize `action-boundaries.yaml`, `data-classification.yaml`, `mcp-tool-map.yaml` for your org

2. **A2A Configuration**
   - Run `python3 core/scripts/generate-a2a-registry.py` to generate `core/a2a/.well-known/agent-registry.json`
   - Start A2A registry server: `python3 -m a2a.registry --port 8080`
   - Set `A2A_REGISTRY_URL` env var or configure in `.antigravity/config.yaml`

3. **Registry Generation**
   - Registry includes all 40 roles as Agent Cards
   - Skills exposed as A2A capabilities
   - Workflows exposed as A2A workflows

4. **Verification**
   - `curl $A2A_REGISTRY_URL | jq '.agents | length'` — should return 40
   - `curl $A2A_REGISTRY_URL | jq '.agents[].skills'` — verify skills listed

## Configuration

- **Skills location**: Referenced via A2A registry; skills not copied locally
- **Commands/shortcuts**: A2A JSON-RPC (`a2a-task.json` → `a2a-artifact.json`)
- **Rules integration**: `.antigravity/rules.md` + policy YAML files govern behavior

## Troubleshooting

- **Registry empty**: Re-run `generate-a2a-registry.py`; check `core/roles/` for role files
- **A2A connection refused**: Verify registry server running on correct port
- **Policy violations**: Check `.antigravity/rules.md` and policy YAML files for conflicts

## Advanced

- **Per-agent config**: Agent Cards in `core/a2a/*.agent-card.json` define capabilities
- **Model routing**: Configure in `core/a2a/agent-registry.json` per agent
- **Tool restrictions**: `mcp-tool-map.yaml` maps MCP tools to A2A capabilities
- **Custom skills**: Add skill definitions to `core/skills/` or `overlays/` then regenerate registry
