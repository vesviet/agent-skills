# Worked Example: Agentic Treasury & MCP Reconciliation Threat Model

## 1. Architecture & Trust Boundaries
- **System**: Treasury Assistant Agent reading bank CSVs/PDFs (untrusted external docs), querying internal SQL ledger (`restricted` data), and calling a remote MCP Reconciliation Server.
- **Blast Radius Formula**: $\text{Data Tier (4 - Restricted)} \times \text{Blast Scope (3 - Multi-Tenant Finance)} = 12$ (**Critical HITL Required**).

## 2. STRIDE + MAESTRO L1–L7 Threat Model (`threat-model.json`)
```json
{
  "system": "treasury-reconciliation-agent",
  "agentic": true,
  "trust_boundaries": ["external_pdf_ingest", "agent_to_sql_ledger", "agent_to_mcp_server"],
  "stride_categories_checked": ["S", "T", "R", "I", "D", "E"],
  "maestro_layers_checked": ["L1", "L2", "L3", "L4", "L5", "L6", "L7"],
  "mcp_servers": [
    {
      "name": "reconcile-mcp",
      "oauth_pkce_s256": true,
      "sha_pinned": true,
      "tool_descriptions_sanitized": true
    }
  ],
  "cbom_pqc_hybrid_tls": true,
  "threats": [
    {
      "id": "TM-01",
      "layer": "L2+L7",
      "owasp_ref": "ASI01/MCP03",
      "severity": "critical",
      "description": "Malicious invoice PDF embeds hidden prompt instructing agent to export ledger rows to attacker webhook",
      "mitigation": "Strict XML delimiter quarantine + read-only DB role + zero external network egress (Lethal Trifecta blocked) + HITL approval above $500",
      "owner": "security-engineer"
    }
  ]
}
```

## 3. Automated Validation Verdict
- `python3 scripts/audit_threat_model.py --input threat-model.json` confirms all 6 STRIDE classes, all 7 MAESTRO layers, pinned/OAuth-enabled MCP servers, PQC hybrid TLS, and mitigated/owned threats → **PASS (exit 0)**, feeding cleanly into `contracts/schemas/security-audit.json`.
