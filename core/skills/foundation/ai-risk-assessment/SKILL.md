---
name: ai-risk-assessment
description: Assess AI/ML system risks using NIST AI RMF 1.0 (Govern/Map/Measure/Manage) and NIST AI 600-1 GenAI Profile (12 risk categories), classify EU AI Act risk tiers, and produce an AI risk register covering hallucination thresholds, model degradation signals, bias exposure, and compliance drift. Use when onboarding a new AI feature, scoping an AI system for delivery, or conducting a periodic AI governance audit.
version: 1.0.0
allowed-tools: ['read_file', 'write_file', 'edit_file', 'create_file', 'search_code', 'run_tests', 'run_linter', 'run_build', 'execute_command']
---

# AI Risk Assessment

Use this skill when a product, feature, or system involves AI/ML components requiring structured risk governance before delivery commitment. Applies NIST AI RMF 1.0, NIST AI 600-1 GenAI Profile, OWASP ASI01–10, and EU AI Act risk tiering.

## When to Use

- onboarding a new AI/LLM feature or autonomous agent workflow
- classifying EU AI Act risk tier and HITL obligations prior to AC freeze
- constructing or reviewing living AI risk registers (`ai-risk-register.json`)
- conducting periodic AI governance and model drift compliance audits

## Core Rules

- **Govern Before Map**: establish policy accountability, human oversight owner, and review cadence before inventorying technical risks (NIST AI RMF is a thinking structure, not checkbox theater)
- **EU AI Act Classification First**: determine tier (*Unacceptable* / *High-risk* / *Limited-risk* / *Minimal-risk*) before locking user stories; down-classification without written rationale fails audit
- **Current EU AI Act Timeline**: **Article 50 transparency obligations and GPAI penalty powers became applicable 2 August 2026** (non-consensual intimate/CSAM prohibitions apply `2026-12-02`); standalone high-risk enforcement lands **`2027-12-02`** and embedded product high-risk **`2028-08-02`**; pre-2025-08-02 GPAI models must comply by `2027-08-02`
- **NIST AI 600-1 12 GenAI Categories**: evaluate Confabulation, CBRN, Cyber/Malicious Code, Data Privacy, Environmental Impact, Harmful Bias, Human-AI Configuration, Info Integrity, IP Infringement, Harmful Content, Value Chain Risks, and Societal Harms
- **Mandatory HITL & Deterministic Fallback**: high-risk and regulated paths prohibit fail-open behavior; classify agent actions as reversible vs irreversible cleanly
- **OWASP ASI01–10 & Multi-Agent Cascades**: trace cascading failure propagation and document circuit-breaker thresholds
- Reference taxonomy & full risk register template: [`references/nist-ai-rmf-and-eu-ai-act-taxonomy.md`](references/nist-ai-rmf-and-eu-ai-act-taxonomy.md) and [`examples/genai-system-risk-register.md`](examples/genai-system-risk-register.md)

## EU AI Act Risk Tier Matrix

| Tier | Representative Scope | Mandatory Delivery Obligations |
| :--- | :--- | :--- |
| **Unacceptable** | Social scoring, manipulative exploitation, unlawful biometric ID | **Prohibited** — halt immediately |
| **High-Risk** | Credit, hiring, healthcare, safety-critical, regulated agents | Conformity assessment, WORM logging, HITL, Art 15 red-teaming |
| **Limited-Risk** | Chatbots, synthetic media, decision-assist drafts | **Article 50 disclosure** (`AIDisclosureBanner`, C2PA provenance) |
| **Minimal-Risk** | Spam filters, benign recommendation sorting | Voluntary governance & monitoring baselines |

## Suggested Process

### 1. Govern & Classify EU AI Act Tier
Assign accountable owner, policy profile, and EU AI Act tier with written justification (`2 August 2026` Art 50 disclosure verified upfront).

### 2. Map System Context & Dependency Chain
Document intended use, impacted protected groups, RAG/training sources, deployment runtime, and model/MCP providers.

### 3. Measure Across 12 NIST AI 600-1 Categories & OWASP ASI
Score likelihood/impact across all 12 GenAI risk categories and map agentic failure modes (`ASI01`–`ASI10`) + reversibility classes.

### 4. Manage Treatments & Emit Living Risk Register
Define measurable hallucination thresholds, drift alerts, HITL triggers, and emit `contracts/schemas/ai-risk-register.json`.

## Red Flags

| Rationalization Thought | Reality & Required Action |
| :--- | :--- |
| "Label this hiring/credit scoring LLM as Limited-Risk so we avoid conformity & HITL gates." | Down-classification without legal rationale breaches EU AI Act & audit gates; classify honestly by Annex III impact first. |
| "Return raw LLM advice directly when confidence drops or fallback fails ('fail-open')." | High-Risk fail-open outputs create unmitigated harm; mandate deterministic fallback routing on errors or low confidence. |
| "Skip NIST AI 600-1 bias & Article 50 disclosure until Q4 post-launch cleanup." | Article 50 has applied since **2 August 2026**; ship upfront disclosure, C2PA marking, and subgroup fairness checks from launch. |
| "Treat AI risk assessment as a one-time pre-launch PDF and never monitor drift." | Model upgrades and prompt shifts create compliance drift; bind automated degradation triggers into living `ai-risk-register.json`. |

## Checklist

- [ ] Governance owner, escalation path, and review cadence assigned
- [ ] EU AI Act risk tier classified with documented rationale (Art 50 active `>= 2026-08-02`)
- [ ] All 12 NIST AI 600-1 GenAI risk categories evaluated for scope and severity
- [ ] Agentic autonomy tier & reversible vs irreversible action classification completed
- [ ] OWASP ASI01–10 alignment & cascading-failure circuit breakers documented
- [ ] Measurable hallucination ceiling, degradation signals, and HITL gates locked
- [ ] `contracts/schemas/ai-risk-register.json` emitted with residual risk acceptance

## Output Contracts

- **`contracts/schemas/ai-risk-register.json`** — EU AI Act tier, NIST AI 600-1 profile, OWASP ASI mitigations, drift indicators, and signed residual risks (`produced_by_role` set cleanly). Skip for non-AI slices.

## Common Rationalizations

| Rationalization | Reality |
|---|---|
| "This is simple, I don't need a spec" | Simple tasks don't need long specs, but they still need acceptance criteria. |
| "I'll write the spec after I code it" | That's documentation, not specification. The spec's value is forcing clarity before code. |
| "Planning is overhead" | Spec-driven development prevents rework; thin vertical slices deliver value faster. |
| "I can skip the verification checklist" | Verification checklists are mandatory gates, not optional suggestions. |
| "Good enough to ship without tests" | Mutation score ≥75% and blast radius verification required per Gate 4. |

## Failure Modes

- **Risk tier down-classified**: feature labeled minimal/limited without rationale. Mitigation: block AC freeze until documented legal classification passes.
- **Fail-open fallback or missing HITL**: autonomous action ships without escalation gate. Mitigation: enforce deterministic fail-closed fallback cleanly.

## Security Guardrails (OWASP ASI)

- **ASI01 Goal Hijack**: require explicit `owasp_asi_alignment` entries when ingesting external RAG/web text.
- **ASI06 Memory Poisoning**: assess RAG/memory provenance under NIST 600-1 Human-AI Configuration.
- **ASI09 Human-Agent Trust Exploitation**: prohibit hiding or waiving HITL / EU AI Act obligations to preserve launch dates.
- **ASI10 Rogue Agents**: declare irreversible vs reversible actions with explicit human gates.

## Related Skills

- **analyze-business-requirements**: apply EU AI Act tiering inside `feature-ticket.json`
- **security-audit**: correlate threat audit findings with AI risk registers
- **red-team-ai-system**: empirically validate Article 15 adversarial resilience thresholds
- **threat-model-system**: pair MAESTRO L1–L7 DFDs with NIST AI 600-1 governance
- **conduct-research**: verify evolving statutory obligations before locking compliance criteria