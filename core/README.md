# Core Pack

This directory is the portable source of truth for the global engineering pack.

> **Core Catalog**: **40 Roles** | **186 Portable Core Skills** (across 22 categories) | **29 Workflows** | **63 Data Contract Schemas**

> **Master Index & Discovery**: [`INDEX.md`](../INDEX.md) | **Machine Registry**: [`a2a/.well-known/role-skill-index.json`](a2a/.well-known/role-skill-index.json)  
> **Historical Audit Snapshot (v5.8.0)**: [`reports/archive/historical-audits/agent-skills-round-2-audit-report.md`](../reports/archive/historical-audits/agent-skills-round-2-audit-report.md)

Everything in `core/` satisfies these invariants:

- no repo-specific absolute paths
- no brand-specific content assumptions
- no site-specific publish logic
- reusable across multiple repositories with local adaptation only
- 100% core skills owned by at least one Primary role

## Structure

- [rules](rules/README.md): global always-on engineering rules and code guidelines
- [roles](roles/README.md): 40 principal-level role definitions with 40 dedicated review checklists
- [skills](skills/README.md): 186 portable skills across 22 categories
- [workflows](workflows/README.md): 29 end-to-end multi-agent operating procedures
- [contracts](contracts/README.md): 63 JSON Schema Draft 2020-12 data contract specifications
- [policies](policies/README.md): machine-readable action boundaries and data classification
- [a2a](a2a/README.md): Agent-to-Agent 1.0 JSON-RPC/SSE protocol and agent registry
- [prompts](prompts/README.md): prompt engineering assets and PromptOps evals
- [scripts](scripts/README.md): 23 automated core pack validators and registry generators
- [config](config/README.md): optional environment helpers
- [adapter-parity](adapter-parity.md): multi-agent adapter parity tracking

Use `core/` when you want the generic engineering foundation without any org-local overlay.

Last updated: 2026-12-19
