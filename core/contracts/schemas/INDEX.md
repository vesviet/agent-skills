# Contract Schemas Index

**63 schemas** | Bundled examples checked by `validate-contracts.py` | Examples: 63/63

These schemas define machine-readable handoff contracts between agent roles. Each schema follows the `contract_type` discriminator convention for structured outputs.

---

## Quick Reference

| Schema | Title | Has Example | Has `contract_type` |
|--------|-------|:-----------:|:-------------------:|
| **Solution & Governance** | | | |
| `solution-brief.json` | Solution Brief | ✅ | ✅ |
| `ai-risk-register.json` | AI Risk Register | ✅ | ✅ |
| `assumptions-ledger.json` | Assumptions Ledger Specification | ✅ | ✅ |
| **Engineering Delivery** | | | |
| `feature-ticket.json` | Feature Ticket Specification | ✅ | ✅ |
| `technical-delivery-plan.json` | Technical Delivery Plan | ✅ | ✅ |
| `adr-spec.json` | Architecture Decision Record | ✅ | ✅ |
| `architecture-options.json` | Architecture Options Brief | ✅ | ✅ |
| `implementation-result.json` | Implementation Result | ✅ | ✅ |
| `api-contract-spec.json` | API Contract Specification | ✅ | ✅ |
| `deployment-plan.json` | Deployment Plan | ✅ | ✅ |
| `edge-deployment-spec.json` | Edge Deployment Specification | ✅ | ✅ |
| `system-design-spec.json` | System Design Specification | ✅ | ✅ |
| `aws-infra-spec.json` | AWS Infrastructure Specification | ✅ | ✅ |
| `pull-request-spec.json` | Pull Request Specification | ✅ | ✅ |
| `data-pipeline-spec.json` | Data Pipeline Specification | ✅ | ✅ |
| **Quality & Review** | | | |
| `agent-eval-report.json` | Agent Evaluation Report | ✅ | ✅ |
| `code-review-finding.json` | Code Review Finding | ✅ | ✅ |
| `test-report.json` | QA Test Report | ✅ | ✅ |
| `validation-result.json` | Validation Result | ✅ | ✅ |
| `security-audit.json` | Security Audit Report | ✅ | ✅ |
| `performance-audit.json` | Performance Audit Result | ✅ | ✅ |
| `incident-report.json` | Incident Report | ✅ | ✅ |
| `memory-audit-report.json` | Memory Audit Report | ✅ | ✅ |
| **Finance, Accounting & Compliance** | | | |
| `accounting-compliance-review.json` | Vietnam Accounting Compliance Review | ✅ | ✅ |
| `period-end-closing-report.json` | Period-End Closing Report | ✅ | ✅ |
| `amis-voucher-contract.json` | AMIS Accounting Voucher Contract | ✅ | ✅ |
| `stock-audit-session.json` | Stock Audit Session Contract | ✅ | ✅ |
| `legal-compliance-review.json` | Vietnam Legal Compliance Review | ✅ | ✅ |
| `legal-opinion-contract.json` | Vietnam Legal Opinion Contract | ✅ | ✅ |
| **Design & Content** | | | |
| `design-tokens-spec.json` | Design Tokens Specification | ✅ | ✅ |
| `document-manifest.json` | Document Manifest Specification | ✅ | ✅ |
| `ux-flow-spec.json` | UX Flow Specification | ✅ | ✅ |
| `ui-component-spec.json` | UI Component Specification | ✅ | ✅ |
| `content-handoff.json` | Content Handoff | ✅ | ✅ |
| `content-audit-report.json` | Content Audit Report | ✅ | ✅ |
| `documentation-handoff.json` | Documentation Handoff | ✅ | ✅ |
| `learning-handoff.json` | Learning Handoff | ✅ | ✅ |
| `learning-assessment-report.json` | Learning Assessment Report | ✅ | ✅ |
| `research-report.json` | Research Report Specification | ✅ | ✅ |
| `data-analysis-report.json` | Data Analysis Report | ✅ | ✅ |
| `schema-migration.json` | Schema Migration Plan | ✅ | ✅ |
| **SEO & Publishing** | | | |
| `seo-content-brief.json` | SEO Content Brief | ✅ | ✅ |
| `seo-audit-report.json` | SEO Audit Report | ✅ | ✅ |
| `seo-metadata.json` | SEO Metadata | ✅ | ✅ |
| `seo-weekly-board.json` | SEO Weekly Board | ✅ | ✅ |
| `series-article.json` | Series Article | ✅ | ✅ |
| **MMO & Growth Engineering** | | | |
| `mmo-campaign-spec.json` | MMO Campaign Specification | ✅ | ✅ |
| `mmo-roi-report.json` | MMO Campaign ROI Report | ✅ | ✅ |
| **A2A Protocol (Agent-to-Agent)** | | | |
| `a2a-task.json` | A2A Task Delegation | ✅ | — |
| `a2a-task-status.json` | A2A Task Status | ✅ | — |
| `a2a-task-progress.json` | A2A Task Progress Event | ✅ | — |
| `a2a-artifact.json` | A2A Task Artifact | ✅ | — |
| `a2a-task-cancel.json` | A2A Task Cancel Request | ✅ | — |
| `a2a-message.json` | A2A Message | ✅ | — |
| `a2a-jsonrpc-envelope.json` | A2A JSON-RPC 2.0 Envelope | ✅ | — |
| `a2a-push-notification-config.json` | A2A Push Notification Config | ✅ | — |
| `coordination-plan.json` | Coordination Plan | ✅ | ✅ |
| **Agent Infrastructure** | | | |
| `agent-card.json` | A2A Agent Card | ✅ | — |
| `agent-skills-discovery.json` | agentskills.io Discovery Manifest Schema | ✅ | ✅ |
| `agent-trace-span.json` | Agent Trace Span | ✅ | — |
| `compact-working-state.json` | Compact Working State Specification | ✅ | ✅ |
| `compliance-report.json` | Agent Discovery & Readiness Compliance Report | ✅ | ✅ |
| `mcp-server-card.json` | Model Context Protocol (MCP) Server Card | ✅ | ✅ |

---

## Detailed Schema Descriptions

See the per-category files below for the full description of each schema. The schema files themselves live next to this index in `core/contracts/schemas/`.

### Solution & Governance

See [`references/detailed/01-solution-and-governance.md`](references/detailed/01-solution-and-governance.md).

### Engineering Delivery

See [`references/detailed/02-engineering-delivery.md`](references/detailed/02-engineering-delivery.md).

### Quality & Review

See [`references/detailed/03-quality-and-review.md`](references/detailed/03-quality-and-review.md).

### Finance, Accounting & Compliance

See [`references/detailed/04-finance-accounting-and-compliance.md`](references/detailed/04-finance-accounting-and-compliance.md).

### Design & Content

See [`references/detailed/05-design-and-content.md`](references/detailed/05-design-and-content.md).

### SEO & Publishing

See [`references/detailed/06-seo-and-publishing.md`](references/detailed/06-seo-and-publishing.md).

### A2A Protocol (Agent-to-Agent)

See [`references/detailed/07-a2a-protocol.md`](references/detailed/07-a2a-protocol.md).

### Agent Infrastructure

See [`references/detailed/08-agent-infrastructure.md`](references/detailed/08-agent-infrastructure.md).

## Usage

### In Skills

Every skill that produces structured output references a contract in its `## Output Schema` section:

```markdown
## Output Schema

Use: `contracts/schemas/implementation-result.json`
```

### Validation

```bash
# Validate a contract instance against its schema (requires ajv-cli)
npx ajv validate -s contracts/schemas/implementation-result.json -d my-output.json
```

### Cross-references

The primary delivery chain references:

```
feature-ticket.json
  → technical-delivery-plan.json (Technical Lead)
    → implementation-result.json (per slice, Developer)
      → code-review-finding.json (Reviewer)
        → test-report.json (QA Engineer)
          → validation-result.json (phase gate, Agent Coordinator)
```

The retail inventory & accounting chain references:

```
stock-audit-session.json
  → amis-voucher-contract.json (adjustment entries: TK 1381 / TK 3381)
    → period-end-closing-report.json (financial period cut-off & trial balance)
```

The legal compliance & opinion review chain references:

```
legal-compliance-review.json
  → legal-opinion-contract.json (formal statutory position & risk qualification)
```

---

## Ownership

| Schema | Produced by | Consumed by |
|--------|-------------|-------------|
| `solution-brief.json` | Solution Architect | Technical Architect, Business Analyst, Product Manager, Agent Coordinator, Researcher |
| `ai-risk-register.json` | Business Analyst, Project Manager, Security Engineer | Product Manager, Technical Architect, Security Engineer, Agent Coordinator |
| `assumptions-ledger.json` | Business Analyst, Task Planner | Technical Lead, Product Manager, Developer, Agent Coordinator |
| `feature-ticket.json` | Business Analyst | Technical Architect, Technical Lead, Backend/Frontend Developer, Data Analyst, SEO Analyst |
| `technical-delivery-plan.json` | Technical Lead | Backend Developer, Frontend Developer, Mobile Engineer, QA Engineer, Reviewer, Agent Coordinator |
| `adr-spec.json` | Technical Architect | Backend Developer, Frontend Developer, Mobile Engineer, Cloudflare Engineer |
| `architecture-options.json` | Technical Architect, Researcher | Technical Architect (for ADR), Technical Lead |
| `implementation-result.json` | Backend/Frontend/Mobile/3D/Cloudflare Engineer | Technical Lead, Reviewer, QA Engineer, Agent Coordinator |
| `api-contract-spec.json` | Backend Developer | Frontend Developer, Mobile Engineer, Technical Writer, Technical Lead |
| `deployment-plan.json` | DevOps Engineer | Project Manager, SRE, Technical Lead |
| `edge-deployment-spec.json` | Cloudflare Engineer | DevOps Engineer, SRE, Agent Coordinator |
| `system-design-spec.json` | System Engineer | AWS Engineer, DevOps Engineer, Cloudflare Engineer, SRE |
| `aws-infra-spec.json` | AWS Engineer | DevOps Engineer, SRE, Security Engineer, System Engineer |
| `pull-request-spec.json` | Backend/Frontend/Mobile Engineer, Technical Lead | Reviewer, Technical Lead, Product Manager, Agent Coordinator |
| `code-review-finding.json` | Reviewer | Developers, Technical Lead, QA Engineer, Agent Coordinator |
| `test-report.json` | QA Engineer | Technical Lead, Reviewer, Project Manager, Agent Coordinator |
| `agent-eval-report.json` | SDET, QA Engineer | Technical Lead, Prompt Engineer, Reviewer, Agent Coordinator |
| `validation-result.json` | QA Engineer, Agent Coordinator | Technical Lead, Agent Coordinator (phase gate) |
| `security-audit.json` | Security Engineer | Technical Lead, Reviewer, DevOps Engineer |
| `performance-audit.json` | Frontend Developer (via perf-profiling), SRE | Technical Lead, Backend Developer |
| `incident-report.json` | SRE | Technical Writer, Technical Lead, Project Manager |
| `memory-audit-report.json` | Prompt Engineer, Security Engineer | Prompt Engineer, Security Engineer, Agent Coordinator |
| `accounting-compliance-review.json` | Vietnam Accounting Specialist | Business Analyst, Backend Developer, E-commerce Engineer, Data Analyst, QA Engineer, Security Engineer, Agent Coordinator, qualified human reviewers |
| `period-end-closing-report.json` | Vietnam Accounting Specialist | Chief Accountant, CFO, Legal Representative, qualified human reviewers, Tax Authority auditors |
| `amis-voucher-contract.json` | Vietnam Accounting Specialist, Data Engineer | Chief Accountant, MISA AMIS ERP, Auditor |
| `stock-audit-session.json` | Store Manager, Inventory Counter | Vietnam Accounting Specialist, Operations Manager, Lakehouse ETL |
| `legal-compliance-review.json` | Vietnam Legal Counsel | Business Analyst, Solution Architect, Security Engineer, Vietnam Accounting Specialist, Executive Management, qualified human legal counsel |
| `legal-opinion-contract.json` | Vietnam Legal Counsel | Business Analyst, Technical Architect, Legal Representative, General Counsel, qualified practicing lawyers |
| `design-tokens-spec.json` | UI/UX Designer | Frontend Developer, Mobile Engineer, QA Engineer, Technical Lead |
| `document-manifest.json` | Content Writer, Data Analyst, Technical Writer, UI/UX Designer | Reviewer, QA Engineer, Publisher, Stakeholders |
| `ux-flow-spec.json` | UI/UX Designer | Frontend Developer, Backend Developer, QA Engineer, Technical Lead |
| `ui-component-spec.json` | UI/UX Designer | Frontend Developer, Mobile Engineer, QA Engineer |
| `content-handoff.json` | Content Writer | SEO Analyst, Content Manager (editorial approval), Publisher/User (release), Reviewer, Vietnam Legal Counsel when applicable |
| `documentation-handoff.json` | Technical Writer | DevOps Engineer, SRE, Publisher |
| `learning-handoff.json` | Teacher | Learner, Content Writer |
| `learning-assessment-report.json` | Teacher | Learner, Senior Faculty, Curriculum Coordinator, human educators |
| `research-report.json` | Researcher | Business Analyst, Technical Architect, Data Analyst |
| `data-analysis-report.json` | Data Analyst | Business Analyst, Product Manager, Researcher |
| `schema-migration.json` | Data Engineer, Backend Developer | DevOps Engineer, SRE, QA Engineer |
| `seo-content-brief.json` | SEO Analyst | Content Writer |
| `seo-audit-report.json` | SEO Analyst | Content Writer, Technical Lead (site fixes) |
| `seo-metadata.json` | SEO Analyst | Content Writer, Frontend Developer |
| `seo-weekly-board.json` | Task Planner, SEO Analyst | Content Writer, Project Manager |
| `series-article.json` | Content Writer, SEO Analyst | Publisher, Frontend Developer |
| `mmo-campaign-spec.json` | MMO Engineer | Technical Lead, DevOps Engineer, Reviewer, Agent Coordinator, Data Analyst |
| `mmo-roi-report.json` | MMO Engineer, Data Analyst | Product Manager, Agent Coordinator, Technical Lead, Business Analyst |
| `coordination-plan.json` | Agent Coordinator | All execution roles, Project Manager |
| `a2a-task.json` | Agent Coordinator | All agent roles |
| `a2a-task-status.json` | Any agent role | Agent Coordinator |
| `a2a-task-progress.json` | Any agent role | Agent Coordinator |
| `a2a-artifact.json` | Any agent role | Agent Coordinator, receiving agent |
| `agent-card.json` | Agent Infrastructure | Agent Coordinator, client systems |
| `agent-skills-discovery.json` | Agent Discovery Engineer, Cloudflare Engineer | Agent Coordinator, external orchestrators, client SDKs |
| `agent-trace-span.json` | Any instrumented role | Agent Coordinator, SRE, Observability stack |
| `compact-working-state.json` | Agent Coordinator, Prompt Engineer | Agent Coordinator, Reviewer, Researcher, Prompt Engineer |
| `compliance-report.json` | Agent Discovery Engineer | Agent Coordinator, Security Engineer, Cloudflare Engineer, Solution Architect |
| `mcp-server-card.json` | Agent Discovery Engineer, Technical Architect | Agent Coordinator, MCP clients, Tool consumers |
