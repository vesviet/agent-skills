# Worked Example: Compromised MCP OAuth Token Incident & EU CRA Containment

## 1. Alert & Immediate Containment
- **Trigger**: TruffleHog + OCSF-99001 alert flags accidental logging of short-lived MCP OAuth bearer token and anomalous read query from an EU SaaS tenant pod.
- **Containment Actions (`t+4m`)**: Revoked SPIFFE SVID for `spiffe://prod.internal/ns/agents/sa/billing-mcp`, applied Cilium deny-all egress policy on the pod, disabled billing-mcp feature flag, and rotated downstream DB & MCP OAuth signing keys.

## 2. Triage Gate Input (`triage.json`)
```json
{
  "incident_id": "INC-2026-1128-01",
  "contained": true,
  "eu_cra_in_scope": true,
  "actively_exploited": true,
  "findings": [
    {
      "id": "CVE-2026-4410",
      "cvss_v4": 8.4,
      "epss_pct": 28.5,
      "in_cisa_kev": true,
      "reachable": true
    },
    {
      "id": "CVE-2026-1099",
      "cvss_v4": 7.5,
      "epss_pct": 1.2,
      "in_cisa_kev": false,
      "reachable": false
    }
  ]
}
```

## 3. Gate Output & Post-Incident Closure
- `python3 scripts/triage_cve_sla.py --input triage.json` classifies `CVE-2026-4410` as `24h_eu_cra_early_warning` (due to `eu_cra_in_scope && actively_exploited`), marks `CVE-2026-1099` as `vex_not_affected`, confirms `contained: true`, and passes exit 0.
- Responder files ENISA/CSIRT 24h early warning, ships redacted patch + OTel logger scrub filter, and emits `contracts/schemas/incident-report.json` + `contracts/schemas/security-audit.json`.
