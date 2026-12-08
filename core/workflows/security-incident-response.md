---
description: Workflow for responding to a confirmed or suspected security incident with controlled disclosure, containment, and safe remediation
---

## Security Incident Response Workflow

Use this workflow when a confirmed or suspected security vulnerability, breach, or attack is active and requires structured, safe handling without public disclosure before mitigation.

### When To Use

- a vulnerability is reported by a researcher, user, or monitoring system
- active exploitation or unauthorized access is suspected
- sensitive data exposure is possible
- a supply chain or dependency attack is suspected

### Prerequisites

- the incident is real enough to act on (even suspected is sufficient)
- security-engineer or equivalent on-call is aware
- the team understands that no disclosure in user-visible artifacts (commits, changelogs, Slack) before the fix is shipped

### Workflow Steps

#### 1. Confirm And Classify The Incident

Role: **Security Engineer**, **Technical Lead**

Determine:

- is the report credible? (evidence of exploit, scan result, or PoC)
- what is the attack surface? (endpoint, dependency, config, authentication)
- what data or systems are at risk?
- is this active exploitation or a theoretical vulnerability?

Do not share vulnerability details in public channels, commit messages, or user-visible issue trackers.

Use skill: `conduct-research`

#### 2. Contain The Blast Radius Immediately

Role: **SRE**, **Security Engineer**, **DevOps Engineer**

Use skill: `respond-security-incident`

Take the fastest safe mitigation first:

- disable the affected endpoint or feature flag
- rotate compromised credentials or tokens immediately
- isolate or scale down the affected service
- block the attack path at the network or WAF layer if possible
- revoke active sessions if authentication is compromised

Apply **Zero-Trust containment**: revoke the compromised workload's SPIFFE/SPIRE identity (SVID) and apply an automated Cilium NetworkPolicy quarantine to microsegment the affected pod/service — this enforces kernel-level eBPF isolation within milliseconds without waiting for manual iptables changes. If a SOAR platform (Tines, Cortex XSOAR) is available, trigger the automated quarantine playbook.

Under **NIST CSF 2.0 Govern (GV.RR)**, incident commanders have pre-authorized power to isolate infrastructure, revoke tokens, or take services offline without waiting for ad-hoc executive approval — exercise this authority, then notify stakeholders.

Do not wait for root cause analysis before containment.

#### 3. Scope The Impact

Role: **Security Engineer**, **Backend Developer**, **Reverse Engineer**

Answer:

- what data was accessible during the exposure window?
- which suspicious binaries, compiled extensions, or obfuscated bundles require static/behavioral deconstruction (**Reverse Engineer**)?
- which users, tenants, or environments are affected?
- is the data classified as confidential or restricted per `core/policies/data-classification.yaml`?
- is there evidence of exfiltration?

Use the **CycloneDX 1.6 SBOM** (VEX + CBOM) to perform blast radius analysis: query centralized SBOM repositories (Dependency-Track, Anchore, Snyk) to identify all running production images containing a vulnerable component within minutes. Check CBOM entries for any quantum-vulnerable cryptographic algorithms or broken cipher suites if the incident involves cryptographic compromise.

Use skill: `conduct-research`

Do not log or expose raw sensitive values in investigation artifacts.

#### 4. Develop And Review The Fix

Role: **Security Engineer**, **Backend Developer**, **Reviewer**

Rules:

- fix only the security issue — no opportunistic cleanup
- prefer the smallest, most reversible change
- keep the fix in a private branch until approved for disclosure

Use skill: `review-code`

Have a second reviewer confirm the fix before shipping.

#### 5. Test The Fix

Role: **Backend Developer**, **QA Engineer**, **Security Engineer**

Use skill: `write-tests`

Verify:

- the exploit path is closed
- regression coverage added for the vulnerable code path
- no new attack surface introduced by the fix

#### 6. Ship Through The Normal Emergency Path

Role: **Backend Developer**, **DevOps Engineer**

Use skill: `commit-code`

Do not create a commit until the user explicitly confirms that commit action.
Do not push, create a tag, or publish a release until the user explicitly confirms that specific action.

Coordinate security advisory timing with stakeholders before pushing to public repos.

#### 7. Disclose And Notify

Role: **Technical Lead**, **Security Engineer**

After the fix is shipped:

- notify affected users or tenants if required by policy or regulation
- publish a security advisory in coordination with stakeholders
- update CVE or vulnerability database entries if applicable
- notify downstream consumers of affected APIs or libraries
- submit mandatory EU CRA ENISA/CSIRT 24h early-warning notification (and 72h follow-up / 14d final report) for actively exploited vulnerabilities in EU product scope

Disclosure must happen after the fix is deployed, not before.

#### 8. Conduct Post-Incident Review

Role: **Security Engineer**, **Technical Lead**, **Technical Writer**

Capture blameless:

- timeline: detection, containment, fix, disclosure
- root cause and contributing factors
- what monitoring or controls failed to catch it earlier
- action items to prevent recurrence

### Critical Rules

- never disclose vulnerability details in public commits, changelogs, or issue titles before the fix is shipped
- classify all investigation artifacts at `confidential` or `restricted` per `core/policies/data-classification.yaml`
- requires_approval for any data export or user data access during investigation
- rotate all secrets in the blast radius — do not try to determine exactly which ones were accessed
- for vulnerability prioritization, apply the 2026 triage triad: `CVSS 4.0 (Impact) × EPSS (Exploit Probability) × CISA KEV (Active Exploitation)` — EPSS >10% or CISA KEV listing requires 24–48 hour patching regardless of base CVSS score
- post-incident RCA findings must update the corporate risk register and CI/CD policy gates per NIST CSF 2.0 Govern (GV.OV) continuous feedback loop

### Checklist

- [ ] incident confirmed and classified
- [ ] blast radius contained immediately
- [ ] impact scope determined without exposing raw data
- [ ] fix developed in a private branch
- [ ] fix reviewed by a second security-aware reviewer
- [ ] fix tested — exploit path closed and regression covered
- [ ] fix shipped through emergency path with explicit approvals
- [ ] disclosure coordinated and timed after fix
- [ ] post-incident review completed with action items

### Related Workflows

- [Hotfix Production](hotfix-production.md)
- [Revert Deployment](revert-deployment.md)
- [Troubleshooting](troubleshooting.md)

### Related Skills

- **conduct-research**: Investigate vulnerability scope and impact
- **respond-security-incident**: Zero-Trust SVID/eBPF containment, CVSS4xEPSSxKEV triage, and EU CRA 24h reporting
- **review-code**: Review security-critical fix before shipping
- **write-tests**: Add regression coverage for the vulnerable path
- **commit-code**: Prepare approved fix for delivery
- **meeting-review**: Escalate cross-role incident decisions

### Failure Modes

- **Containment delayed by approval chain**: a confirmed breach is not contained because the responder set is unclear. **Mitigation:** pre-authorize the responder set per NIST CSF 2.0 Govern (GV.RR); surface the uncontained exposure window in the incident report.
- **Blast radius not computed**: containment does not account for the affected services and credentials. **Mitigation:** run a CycloneDX 1.6 SBOM blast-radius query before any containment action; route through `core/a2a/.well-known/agent-registry.json` for the service inventory.
- **Credential rotation incomplete**: rotation covers the surface credential but misses downstream sessions, caches, or replicas. **Mitigation:** enumerate every consumer of the credential before rotating; verify the rotation is complete with a smoke test.
- **CVE prioritization on raw score alone**: CVSS 4.0 score is treated as the only signal. **Mitigation:** use the CVSS 4.0 x EPSS x CISA KEV triage triad; deprioritize vulnerabilities that are not yet weaponized or are unreachable in the live dependency graph.
- **Disclosure copy leaks to public channels**: a draft advisory is sent to a public channel before internal review. **Mitigation:** require the disclosure to pass a human reviewer and route to a private channel first; surface the leak in the postmortem.

### Output Contracts

When this workflow produces a structured handoff, emit:

- **`contracts/schemas/incident-report.json`** — Required fields: symptom, scope, blast radius, containment actions, CVE / advisory id, rotation evidence, and follow-up postmortem reference.
- **`contracts/schemas/coordination-plan.json`** — When containment cascades to multiple services; route through the coordinator.
- **`contracts/schemas/document-manifest.json`** (or frontmatter block) — when the disclosure is published; capture the CVE id, the fix version, and the user-facing advisory.

### Security Guardrails (OWASP ASI)

- **ASI03 Identity & Privilege Abuse**: incident response credentials must be scoped to the pre-authorized responder set; reject actions that request broader scopes than the role's `action-boundaries.yaml` profile allows.
- **ASI04 Supply Chain**: every containment action must be schema-validated against the expected manifest; treat unknown tooling as untrusted.
- **ASI07 Inter-Agent Communication**: the incident is consumed by security, SRE, and release roles; emit structured `incident-report.json` so each role can validate the containment.
- **ASI09 Human-Agent Trust Exploitation**: do not present the incident as "contained" without end-to-end verification and a documented blast-radius check; surface the residual exposure honestly.
