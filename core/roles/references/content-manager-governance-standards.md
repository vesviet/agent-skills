# Content Manager Governance Standards & Quality Protocols

This reference documents the decision aids Content Manager may use for commissioning, reviews and portfolio triage. Thresholds are signals or rubric criteria, not guarantees of search performance; apply them with documented scope, sources, measurement windows and exceptions. Approval here means editorial approval only, not permission to publish, deploy or modify URLs.

---

## 1. Information Gain Rubric Use (when required)

Use the canonical rubric in `core/skills/content/audit-content/references/information-gain-rubric.md` only when competitive differentiation is in scope. It owns dimensions, weights, score bands and applicable threshold; record evidence and limitations rather than duplicating a second scoring matrix here.

### 1.1 Value dimensions (descriptive)

| Dimension | Operational description | Review prompt |
| :--- | :--- | :--- |
| **Primary data & benchmarks** | Original measurements or authorized telemetry when relevant and available. | Is the method reproducible, scoped and useful to the reader? |
| **Production cases** | Authorized incident, migration or field evidence. | Is it genuine, permissioned and safely disclosed? |
| **Architecture & frameworks** | Useful workflows, decision models or integration patterns. | Is it relevant beyond public documentation without exposing confidential details? |
| **Nuanced trade-offs** | Evidence-backed analysis of alternatives and constraints. | Are alternatives represented fairly and accurately? |
| **Interactive assets** | Tools, calculators or reproducible artifacts. | Do they improve understanding and have a maintenance owner? |


---

## 2. SME Expertise, Attribution & Consent

Verify identity and relevant qualifications to the degree required by the content and audience. Minimize personal data collection and retention; profile links or markup are not substitutes for qualification review.

Before recording or using interview material, document consent for purpose, attribution, intended channels and reuse, access, retention, and withdrawal. Use only authorized material, redact confidential or personal information, and honor withdrawal and retention requirements. Trace attributed claims to an authorized source reference and timestamp when available.

Do not invent or imply credentials, quotes, experience, or endorsements. If AI assistance disclosure may apply, record the applicable platform/jurisdiction check and route uncertain legal interpretation to Vietnam Legal Counsel. Editorial approval does not substitute for consent or legal review.

---

## 3. Content Health Signals & Lifecycle Triage

Use ranking, citation and factual-freshness metrics to prioritize human review. Define data source, baseline, query/locale scope, comparison window, sample size and confidence. AI citation metrics are volatile; do not infer site-wide decay from a single sampling run.

### 3.1 Review signals
- Search performance: compare like-for-like impressions and position over a documented period.
- AI-answer visibility: use repeated, dated samples per engine and query; record sampling method and uncertainty.
- Factual/temporal risk: verify version-sensitive claims against current authoritative sources; age alone is a cue to review, not proof of error.

### 3.2 Triage actions, response targets and approvals
Set a response target after triage; it controls when to review or decide, not an automatic content change.

| Action | Typical evidence/decision | Execution control |
| :--- | :--- | :--- |
| Quick patch / rewrite | Verified factual, quality or intent gap; scoped brief | Writer authors; Content Manager approves editorially |
| Consolidation / redirect | Cannibalization evidence, URL map, traffic/backlink impact | Human approval and rollback plan; authorized implementation |
| Retirement / 410 | Obsolescence, obligations, traffic/backlink and replacement review | Explicit approval and recovery plan; authorized publisher/deployer executes |

Review cadence and target dates should reflect impact, uncertainty, legal obligations and available capacity. Never automatically rewrite, redirect, decommission or delete based only on a metric threshold. Preserve evidence and obtain required owner/policy approval before URL changes; define rollback or recovery where feasible.

---

## 4. Safe Multi-Channel Distribution & Semantic Drift Prevention

During compression, retain material trade-offs, prerequisites, safety warnings and failure modes. Review attribution and source scope where applicable; adapt the checks to the target format and channel policy.

### 4.1 Format Conversion Guidelines

| Source Format | Repurposed Target | Possible Reductions | Preserve When Material |
| :--- | :--- | :--- | :--- |
| **Technical article** | **LinkedIn post** | Detailed code blocks; secondary setup steps | Primary trade-off, qualification or downside |
| **Technical article** | **Short thread** | Long derivations; redundant context | Boundary conditions, evidence and source link |
| **Technical article** | **Executive summary** | Implementation details outside the audience's scope | Security caveats, dependencies and impact limits |
| **Technical article** | **Video script** | Dense prose, nonessential tables | Prerequisites and accurate claim context |

### 4.2 Semantic Drift Prevention Checklist

Before distribution, check that derivatives preserve material claims, constraints, caveats and source attribution appropriate to their channel. Confirm rights/consent when repurposed material includes people or assets, and route external publication to the authorized publisher.

- [ ] **Trade-Off Preservation:** Are material alternatives and limitations retained?
- [ ] **Prerequisite Fidelity:** Are relevant hardware, software, audience or version constraints accurately summarized?
- [ ] **Safety & Failure Context:** Are material warnings and failure conditions retained?
- [ ] **Attribution:** Is source/canonical attribution included where required by channel or policy?
- [ ] **Claim Fidelity:** Are derivative claims supported by the authorized source material?

---

## 5. Editorial Review Principles

Before commissioning or approving content, assess whether the brief has a clear audience need, defensible angle, suitable evidence plan and appropriate reviewers. Require original data, SME input or interactive assets only when they are relevant, available and authorized; otherwise record the limitation, rescope or request research.

During review, check factual accuracy, source traceability, audience fit, useful differentiation when required, contextual style, privacy/consent, applicable legal/SME review and the requested deliverable. A style diagnostic or Information Gain score is evidence for editorial judgment, not an automatic approval or rejection. Record the Content Manager's decision and rationale in the handoff.

Editorial approval means the reviewed revision meets editorial requirements. It does not authorize production deployment, publication, URL changes, commit or push. A separately authorized publisher/user must confirm the exact artifact revision and target under repository policy before release.

---

Last updated: 2026-12-19
