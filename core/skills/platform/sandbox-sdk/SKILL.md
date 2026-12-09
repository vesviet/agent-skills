---
name: sandbox-sdk
description: Run untrusted code and AI interpreters safely inside isolated Cloudflare Sandbox SDK containers with egress, CPU, and filesystem quotas. Use when executing user or LLM scripts on the edge.
version: 1.0.0
allowed-tools: ['read_file', 'write_file', 'edit_file', 'create_file', 'search_code', 'run_tests', 'run_linter', 'run_build', 'wrangler_deploy', 'execute_command']
---

# Sandbox SDK

Build secure, isolated code execution environments on Cloudflare Workers using **Sandbox SDK 1.0** and DO-managed **Cloudflare Containers**.

See `references/sandbox-sdk-patterns.md` for quick reference, core patterns, retrieval sources, required configuration, and 2026 resource constraints.

## When to Use

- running LLM-generated code in isolation via DO-owned `this.ctx.container`
- executing user-submitted scripts safely with fast (~648ms median) cold starts
- persisting or resuming coding-agent workspaces with filesystem snapshots (beta)
- needing sandboxed compute with explicit resource and egress quotas on the edge

## Core Rules

- Do NOT use internal clients (`CommandClient`, `FileClient`) — use standard Sandbox SDK 1.0 `sandbox.*` wrappers and `this.ctx.container` lifecycle ownership inside the Sandbox Durable Object.
- The Worker entrypoint script MUST explicitly include `export { Sandbox } from '@cloudflare/sandbox'`.
- Do not skip `destroy()` calls on temporary sandboxes (or use filesystem snapshots cleanly when pausing agent workspaces) to avoid resource leaks.
- Keep container images lean in the Dockerfile to optimize startup (~648ms median cold start) and image pull latency.
- Always set explicit resource limits including `timeout_ms` (up to 30,000 ms per invocation), `memory_mb`, and `cpu_ms` to prevent unbounded execution.
- Manage network isolation by routing necessary sandboxed network requests through default-deny egress callbacks on the `env.SANDBOX` binding.
- Adhere to overarching policy `core/policies/execution-sandbox.md` (Tier 4 Managed Cloud Sandbox) for universal resource quotas and containment standards.

## Suggested Process

1. Verify prerequisites by running `docker info` to ensure daemon availability.
2. Initialize container layouts and configure wrangler.jsonc containers binding block.
3. Establish custom workspace directories and write required scripts in the container volume.
4. Call `runCode` or `exec` to run isolated computations inside the sandbox.
5. Invoke `destroy` on the active sandbox instance to free server resources.

## Checklist

- [ ] Sandbox SDK package is installed and Docker is operational.
- [ ] Wrangler config declares the containers block and matching DO migration.
- [ ] Worker code includes the explicit export statement for Sandbox class.
- [ ] Code interpreter context is correctly initialized.
- [ ] Sandbox instances are cleaned up or destroyed after operations.
- [ ] Explicit resource limits (`timeout_ms`, `memory_mb`, `cpu_ms`) are configured for sandbox executions.
- [ ] Network isolation is managed securely, routing necessary fetches through the allowed host callback via `env.SANDBOX`.

## Common Rationalizations


| Rationalization Thought | Reality |
|---|---|
| "Execute untrusted user/AI code inside the main Worker isolate via `eval` or `Function`." | Untrusted code must run inside isolated Sandbox SDK containers with strict resource/network quotas. |
| "Grant unrestricted egress internet access to code-execution sandboxes by default." | Default-deny outbound network policy prevents SSRF, metadata theft, and C2 callbacks. |
| "Skip command timeouts, disk caps, and output size limits on sandbox runs." | Unbounded stdout/CPU loops exhaust container pools rapidly. |


## Red Flags


- Executing untrusted snippets outside isolated Sandbox SDK containers
- Sandbox containers deployed with unrestricted outbound network egress
- Missing CPU timeout, memory ceiling, or stdout byte truncation guards
- Direct filesystem or secret env injection into user-controlled sandboxes


## Failure Modes

- **Sandbox input not validated**: a sandbox runs untrusted input without schema validation. **Mitigation:** validate every input against the declared `inputSchema` before dispatch; reject inputs that fail validation.
- **Sandbox network policy too broad**: a sandbox can reach the public internet. **Mitigation:** enforce the least-privilege network policy; reject sandboxes that egress to untrusted domains.
- **Sandbox resource limits unset**: a sandbox runs without CPU or memory limits. **Mitigation:** enforce the default resource limits at the orchestrator; reject sandboxes without limits.
- **Sandbox output not classified**: a sandbox emits output without a `data-classification` tag. **Mitigation:** require a classification tag on every sandbox output; reject unclassified output.

## Output Contracts

When this skill is invoked as part of a coordinated multi-role delivery, emit:

- **`contracts/schemas/edge-deployment-spec.json`** — capture the container/Sandbox Durable Object bindings, `runtime_capabilities.sandbox_sdk`, resource limits, egress policy, and rollback plan. Set `produced_by_role: cloudflare-engineer`.

Skip emission for local sandbox experimentation where no downstream handoff is expected.

## Security Guardrails (OWASP ASI)

- **ASI04 Supply Chain**: Sandbox SDK and container runtime versions must be schema-validated against the expected manifest; treat unknown versions as untrusted.
- **ASI05 RCE Guard**: never construct sandbox inputs, container commands, or network policy from external content without strict schema validation; align with `core/policies/execution-sandbox.md`.
- **ASI07 Inter-Agent Communication**: the sandbox contract is consumed by Cloudflare Engineer and DevOps; emit a structured contract so each role can validate the rollout.
- **ASI09 Human-Agent Trust Exploitation**: do not present a sandbox as "secure" without the network isolation and container hardening evidence; surface the residual risk honestly.

## Related Skills

- **wrangler**: Deploy containers bindings and monitor edge variables.
- **debug-workers-edge**: Diagnose runtime execution issues on Cloudflare.
- Companion references: `references/api-quick-ref.md` · `references/examples.md`
