---
name: manage-agent-identity
description: Manages the full lifecycle of Non-Human Identities (NHI) for AI agent sessions — including provisioning scoped credentials, enforcing just-in-time access, behavioral baseline monitoring, and secure offboarding. Use when onboarding a new agent role to production, rotating agent credentials, auditing active agent sessions, or responding to anomalous agent behavior.
version: 1.0.0
allowed-tools: ['read_file', 'write_file', 'edit_file', 'create_file', 'search_code', 'run_tests', 'run_linter', 'run_build', 'execute_command']
---

# Manage Agent Identity

Use this skill to govern the **Non-Human Identity (NHI) lifecycle** for AI agent sessions in 2026–2027, where agents routinely outnumber human users 80:1+ and require task-scoped JIT credentials, cryptographic workload attestation, behavioral baselines, and atomic offboarding.

Aligned with **IMDA Model AI Governance Framework for Agentic AI (2026)**, **NIST AI 100-2**, **CSA NHI Guidance**, and **OWASP ASI03**.

## When to Use

- onboarding a new agent role to production infrastructure or MCP gateways
- rotating compromised/expiring agent credentials or issuing JIT task tokens
- auditing active agent sessions for privilege drift, shadow agents, or stale access
- responding to anomalous agent tool calls (`ASI03` / `ASI10`)

## Core Rules

- **Zero Standing Privileges**: ban static API keys and shared service accounts; issue short-lived ephemeral tokens (`TTL <= 60 min` or task duration + 20% buffer) dynamically at runtime
- **Task-Scoped Attenuation (`RFC 8693`)**: mint attenuated down-scoped delegation tokens; agents must never inherit unconstrained human privileges
- **SPIFFE / SPIRE Workload Attestation**: attest workloads cryptographically via SPIFFE X.509/JWT-SVIDs (`spiffe://prod.internal/ns/agents/...`) and re-attest on every token rotation (never auto-renew without re-checking `action-boundaries.yaml`)
- **OAuth `agent_auth` Metadata**: configure `/.well-known/oauth-protected-resource` (RFC 9728), CIMD, and `/auth.md` before authorizing agent clients
- **Formal NHI Registration & Shadow-Agent Discovery**: register every production agent identity (`role`, `human owner`, `policy_profile`) before access; decommission unregistered shadow agents immediately
- **Behavioral Baseline & Anomaly Halts**: declare `expected_tools`, `expected_resources`, and `token_budget_estimated`; halt immediately on scope overage or unexpected tool invocations
- **Atomic Offboarding & Trace Hygiene**: revoke credentials, clear caches, and archive redacted audit spans (`data-classification.yaml`) in one atomic exit step
- Reference specifications & SPIRE manifests: [`references/nhi-lifecycle-and-token-rotation.md`](references/nhi-lifecycle-and-token-rotation.md) and [`examples/agent-identity-spire-workload.yaml`](examples/agent-identity-spire-workload.yaml)

## Suggested Process

### 1. Register NHI Identity & Human Owner
Record role slug (`agent-registry.json`), `session_type: task_scoped`, accountable human owner, `pack_version: "6.0.0"`, and `policy_profile` (`action-boundaries.yaml`).

### 2. Provision Just-In-Time Attenuated Tokens
Mint short-lived SVID/RFC 8693 tokens scoped solely to declared endpoints/files; inject via secret manager at runtime (never in committed files or agent cards).

### 3. Declare Behavioral Baseline & Telemetry Limits
```yaml
session_baseline:
  role: backend-developer
  expected_tools: [read_file, write_file, run_linter, run_tests]
  expected_resources: ["src/api/**", "tests/**"]
  anomaly_thresholds: { unexpected_tool_calls: 3, resource_access_outside_scope: 1 }
```

### 4. Monitor Drift & Execute Atomic Offboarding
Track tool invocations against baseline continuously; upon completion or anomaly, revoke tokens cleanly, purge session context, and emit `contracts/schemas/incident-report.json` if an anomaly tripped revocation.

## Red Flags

| Rationalization Thought | Reality & Required Action |
| :--- | :--- |
| "Issue one long-lived service API key to our agent swarm so tasks don't fail on token expiry." | Standing keys create catastrophic blast radius (`ASI03`); enforce ephemeral JIT SPIFFE/RFC 8693 tokens (`TTL <= 60m`). |
| "Pass the user's full OAuth bearer token down to every sub-agent automatically." | Violates attenuated delegation; sub-agents inheriting caller admin scopes turn prompt injections into full account takeover. |
| "Let an existing dev agent run in production without NHI registration for a week." | Unregistered shadow agents evade monitoring and kill-switches; block production execution without formal NHI registration. |
| "Keep the agent token active overnight after completion for faster retries tomorrow." | Zombie credentials violate atomic offboarding; revoke tokens and clear session state immediately at task exit. |

## Checklist

- [ ] Agent role & accountable human owner registered in centralized NHI registry
- [ ] Credentials are JIT, RFC 8693 task-attenuated, and `TTL <= 60m` (zero static keys)
- [ ] SPIFFE/SPIRE attestation re-validated on initial issuance and every rotation
- [ ] `session_baseline` (`expected_tools`, `expected_resources`, token caps) enforced
- [ ] Active session telemetry checked for scope drift and shadow agents
- [ ] Atomic offboarding revokes tokens and archives PII/secret-redacted audit logs

## Output Contracts

- **`agent_identity.yaml` & `session_baseline.yaml`** — inline/repo registration and behavioral envelope manifests
- **`contracts/schemas/incident-report.json`** — mandatory machine handoff for post-session audit trails or anomaly-triggered revocations (`produced_by_role` set cleanly)

## Common Rationalizations

| Rationalization | Reality |
|---|---|
| "I'll delegate without checking scope" | Delegation without scope validation violates toolbox lock and boundary lock. |
| "The worker can infer context from my full chat history" | Workers receive zero assumed context; every task must be self-contained. |
| "Re-dispatch the reviewer immediately after the fix" | Confirm fix report includes covering tests, exact command, and raw exit-code-0 output first. |
| "Kill the worker now to clean up; I'll grab its diff later" | Merge or cherry-pick edits from share/branch workspaces and verify on root before calling kill. |
| "Let me pause and ask the user if I should run task 2" | Continue executing the approved plan; log minor calls as Ruling and stop only on 4 hard stop conditions. |

## Failure Modes

- **Standing privilege / skipped re-attestation**: tokens outlive tasks or renew silently without checking policy. Mitigation: hard TTL enforcement + mandatory SVID re-attestation per issuance.
- **Unredacted credential trace**: raw secrets leaked into archived telemetry. Mitigation: classify and scrub logs via `data-classification.yaml`.

## Security Guardrails (OWASP ASI)

- **ASI03 Identity & Privilege Abuse**: mandate registered NHI scopes and reject anonymous/shared credentials cleanly.
- **ASI06 Memory & Context Poisoning**: validate session trace integrity before audit ingestion; enforce `session_context: 0` retention post-offboarding.
- **ASI10 Rogue Agents**: halt immediately when tool calls or resource access deviate from declared `session_baseline`.

## Related Skills

- **agent-a2a-protocol**: establish verified SVID identity prior to cross-role A2A task dispatch
- **agent-tool-orchestration**: validate every tool invocation against `action-boundaries.yaml`
- **manage-secrets**: store and rotate underlying workload/KMS secret roots
- **respond-security-incident**: execute emergency SVID revocation on anomaly alerts
- **security-audit**: include NHI registry and shadow-agent checks in full service audits