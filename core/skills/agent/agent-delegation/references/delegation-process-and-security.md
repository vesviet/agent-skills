# Agent Delegation — Process & 2026 Security Reference

Extended guidance for [`../SKILL.md`](../SKILL.md).

## Task Composition & Validation Checklists

- **A2A Task (`contracts/schemas/a2a-task.json`)**: include unique task ID, delegator identity, assignee role, self-contained `task_description`, explicit inputs, output schema ref, measurable success criteria, constraints, and risk tier (`vibe` / `agentic` / `engineering`).
- **A2A Artifact (`contracts/schemas/a2a-artifact.json`)**: confirm `status == completed`, schema-valid result payload, verified success-criteria evidence, and zero unresolved blockers; handle `failed` / `blocked` / `partial` explicitly rather than accepting silent drops.

## 2026 Secure Inter-Agent Delegation Controls

1. **Confused Deputy Prevention**: verify requested permissions/data scopes never exceed the delegator's authority; workers validate task scope on receipt.
2. **Task-Scoped Credentials**: mint short-lived cryptographic credentials per delegation leg; prohibit shared persistent tokens.
3. **Transitive Trust Chain Verification**: on multi-hop chains (`A -> B -> C`), verify cryptographic signatures and scope attenuation across every hop.
4. **Zero-Trust Communication & Data Minimization**: authenticate every poll/update call and pass only minimal sub-task inputs (never full session transcripts or raw PII).
5. **Attestation Hooks**: require hardware-backed environment attestation before transmitting restricted payloads.
