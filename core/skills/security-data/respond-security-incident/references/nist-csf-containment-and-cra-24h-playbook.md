# NIST CSF 2.0 Containment, Triage Triad & EU CRA 24h Playbook

Operational reference for `respond-security-incident` combining NIST CSF 2.0 (`GV.RR` / `GV.OV`), SPIFFE/Cilium Zero-Trust containment, the 2026 CVE Triage Triad, and EU Cyber Resilience Act reporting deadlines.

## 1. Zero-Trust Containment Sequence (`NIST CSF 2.0 GV.RR`)
Execute immediately upon credible exploit or leak indicator (pre-authorized authority):
1. **Identity Revocation**: Revoke affected SPIFFE X.509/JWT-SVID entries in SPIRE, invalidate MCP OAuth tokens, and drop compromised refresh-token families.
2. **Kernel eBPF Quarantine**: Apply Cilium `NetworkPolicy` isolating affected pods from DB/egress while retaining forensics read-only volume snapshot access.
3. **Secret Blast-Radius Rotation**: Rotate EVERY secret/key readable by the compromised workload via `manage-secrets` (ESO / OpenBao / KMS) — assume total exposure of reachable secrets.

## 2. The 2026 CVE & Vulnerability Triage Triad
$$\text{Priority} = f(\text{CVSS 4.0 BTE}, \, \text{EPSS}, \, \text{CISA KEV}, \, \text{AST Reachability})$$

| Condition | Assigned SLA Tier | Mandatory Action |
| :--- | :--- | :--- |
| Actively exploited AND in EU CRA scope | **`24h_eu_cra_early_warning`** | Immediate containment + ENISA/CSIRT 24h notification |
| `in_cisa_kev == true` OR `epss_pct > 10.0` (reachable) | **`24_48h_kev_or_high_epss`** | Emergency hotfix / virtual patch within 24–48h |
| Reachable & `cvss_v4 >= 7.0` | **`7d_high`** | Scheduled security patch within 7 days |
| Reachable & `4.0 <= cvss_v4 < 7.0` | **`30d_medium`** | Normal sprint backlog remediation |
| Proven unreachable via `govulncheck` / call-graph | **`vex_not_affected`** | Emit CycloneDX 1.6 VEX (`code_not_reachable`); track monitoring |

## 3. EU Cyber Resilience Act (CRA) Incident Reporting Timeline (Live Since `2026-09-11`)
- **$\le 24$ Hours (Early Warning)**: Submit initial notification to designated CSIRT & ENISA indicating suspected cross-border/active exploitation impact.
- **$\le 72$ Hours (Vulnerability Notification)**: Provide severity, indicators of compromise, initial mitigation, and user remediation guidance.
- **$\le 14$ Days (Final Report)**: Deliver root-cause summary, deployed patch confirmation, and preventive controls.
- **Controlled Disclosure**: Hold public advisories/commits until fixes reach supported deployment channels; emit `contracts/schemas/incident-report.json` + `contracts/schemas/security-audit.json` cleanly.
