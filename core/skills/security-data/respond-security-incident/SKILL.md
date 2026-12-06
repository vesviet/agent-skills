---
name: respond-security-incident
description: Contain, scope, triage, and coordinate security incidents using NIST CSF 2.0 Govern (GV.RR) Containment-First authority, SPIFFE/SVID & Cilium eBPF microsegmentation, CVSS 4.0 x EPSS x CISA KEV SLA triage, CycloneDX 1.6 SBOM/VEX/CBOM blast-radius analysis, and EU CRA 24h ENISA/CSIRT reporting. Use when active exploitation, credential leaks, or critical CVEs occur.
version: 1.0.0
allowed-tools: ['read_file', 'write_file', 'edit_file', 'create_file', 'search_code', 'run_tests', 'run_linter', 'run_build', 'execute_command']
---

# Respond Security Incident

Use this skill during suspected or confirmed breaches, leaked credentials, compromised MCP/supply-chain packages, or actively exploited CVEs to contain blast radius before root-cause analysis and satisfy EU CRA 24h obligations.

## When to Use

- confirmed or suspected secret/OAuth token exposure or active exploitation
- anomalous agent or workload behavior requiring immediate SVID revocation and eBPF quarantine
- triaging zero-day CVEs or supply-chain advisories across production containers and AI artifacts
- preparing EU CRA 24-hour early-warning notifications (`>= 2026-09-11` live obligation)

## Core Rules

- **Containment First, RCA Second (`NIST CSF 2.0 GV.RR`)**: incident commanders hold pre-authorized authority to revoke SPIFFE/SPIRE SVIDs, apply Cilium eBPF `NetworkPolicy` quarantine, disable compromised flags, and rotate credentials before deep root-cause forensics
- **Blast-Radius Credential Rotation**: rotate ALL credentials potentially reachable during the exposure window; never gamble on trying to prove which token an attacker omitted
- **Zero-Trust & CBOM Blast Radius**: query CycloneDX 1.6 **SBOM + VEX + CBOM** (`Dependency-Track` / `GUAC`) within minutes to enumerate impacted images and quantum-vulnerable/broken ciphers
- **2026 Triage Triad (`CVSS 4.0 × EPSS × CISA KEV`)**: any reachable CVE with `EPSS > 10%` or `CISA KEV` listing mandates 24–48h patching regardless of base CVSS; emit VEX `not_affected` (`code_not_reachable`) for dead paths
- **EU CRA 24h / 72h / 14d Reporting SLA**: actively exploited vulnerabilities or severe incidents in EU scope require **24h ENISA/CSIRT early warning**, **72h formal notification**, and **14d final report**
- **Controlled Disclosure Lock**: never leak vulnerability specifics or secret values in public commits, changelogs, or tickets until after the verified fix ships
- Full playbook, SLA matrix, and CRA timeline: [`references/nist-csf-containment-and-cra-24h-playbook.md`](references/nist-csf-containment-and-cra-24h-playbook.md)

## Suggested Process

### 1. Triage & Immediate Zero-Trust Containment
Revoke compromised SVID/OAuth sessions, trigger eBPF network isolation, and kill compromised runtime flags (`examples/compromised-mcp-token-incident.md`).

### 2. Query SBOM/VEX/CBOM & Compute Remediation SLA
Enumerate affected services and cryptographic keys; run `python3 scripts/triage_cve_sla.py --input triage.json` to enforce `24h` EU CRA early-warning gates and `CVSS 4.0 × EPSS × KEV` prioritization.

### 3. Verify Exploit Closure & Execute Clean Fix
Patch on a private branch with second-reviewer verification and exploit-regression tests (`write-tests`), keeping all investigation artifacts redacted at `confidential`/`restricted` tier.

### 4. Coordinate Disclosure & Update Risk Gates
Emit `contracts/schemas/incident-report.json` + `contracts/schemas/security-audit.json` after fix deployment, update CI/policy gates per `NIST CSF 2.0 GV.OV`, and file EU CRA final dossier if in scope.

## Red Flags

| Rationalization Thought | Reality & Required Action |
| :--- | :--- |
| "Wait for full root-cause proof before revoking the suspect SVID or isolating the pod." | Violates `NIST CSF 2.0 GV.RR`; isolate via eBPF/SVID revocation immediately, then perform forensics safely. |
| "Explain the CVE exploit details inside the hotfix PR commit message." | Public commit leaks alert attackers before rollout finishes; enforce Controlled Disclosure Lock until verified deploy. |
| "That CVE only scores CVSS 6.8, so ignore its CISA KEV and 35% EPSS listing." | Base score alone misleads; `CVSS 4.0 × EPSS × CISA KEV` mandates 24–48h remediation for active exploitation. |
| "Notify ENISA after we finish the full postmortem next week." | EU CRA 24h early-warning clock starts upon awareness of active exploitation (`2026-09-11+`); file within 24 hours. |

## Checklist

- [ ] Compromised SVIDs, sessions, and reachable credentials revoked/rotated across full blast radius
- [ ] Cilium eBPF quarantine / feature-flag kill-switch verified active before deep forensics
- [ ] CycloneDX 1.6 SBOM + VEX + CBOM queried across running workloads
- [ ] `triage_cve_sla.py` executed to enforce `CVSS 4.0 × EPSS × CISA KEV` SLAs & EU CRA 24h check
- [ ] Exploit regression test passes and fix reviewed without premature disclosure
- [ ] `incident-report.json` and `security-audit.json` emitted with redacted secrets & GV.OV follow-up gates

## Output Contracts

- **`contracts/schemas/incident-report.json`** — severity, timeline (`MTTD/MTTR`), containment actions, rotated secret names (never values), and postmortem prevention gates
- **`contracts/schemas/security-audit.json`** — CVE/exploit findings, `cra_compliance` evidence, VEX rationale, and closing verification proof

## Common Rationalizations

| Rationalization | Reality |
|---|---|
| "Security review later" | Threat model and OWASP ASI/ASVS checks required before any implementation slice. |
| "This data isn't sensitive" | All data classified per data-classification.yaml; PII/secrets never in logs. |
| "Supply chain scan is optional" | OWASP AST02 supply chain guard required; SBOM reachability analysis mandatory. |
| "I'll rotate secrets after deploy" | Secrets managed via ExternalSecrets/ESO; no hardcoded values ever. |
| "Red team exercise can wait" | AI red-teaming (prompt injection, model extraction) in pressure evals. |

## Failure Modes

- **Partial token rotation**: rotating surface key while leaving downstream session cache or SPIFFE SVID alive. Mitigation: map all token consumers before closing containment.
- **Uncontained active exploit**: triage marked ready while `contained=false`. Mitigation: `triage_cve_sla.py` fails closed on uncontained active exploitation.

## Security Guardrails (OWASP ASI)

- **ASI03 Identity & Privilege Abuse**: restrict incident-commander credentials strictly to pre-authorized responder profiles; never grant broad permanent admin rights.
- **ASI07 Inter-Agent Communication**: deliver containment status solely via validated `incident-report.json`; never paste live tokens into agent chat logs.
- **ASI08 Cascading Failures**: sever compromised agent delegation chains and MCP links atomically during containment step 1.

## Related Skills

- **security-audit**: formal post-incident security audit and `cra_compliance` documentation
- **manage-secrets**: safe OIDC/ESO secret rotation with verified rollback paths
- **threat-model-system**: update DFD/MAESTRO threat models with newly uncovered exploit paths
- **incident-report**: structure timeline, MTTD/MTTR metrics, and 5 Whys postmortem
- **supply-chain-security**: update GUAC/Dependency-Track SBOM and VEX attestations