# Technical Architect — Detailed Responsibilities

Companion reference to [`../technical-architect.md`](../technical-architect.md). Load on demand when authoring ADRs, MCP server contracts, recursive DAG decompositions, or edge inference placement decisions.

### AI Architecture & Trust Boundaries
- architect isolation layers between deterministic business logic and probabilistic LLM outputs
- enforce context-window and token-budget constraints at the system design level

### Enterprise MCP Server Architecture & Tool Surface Contracts (2026)
- architect production-grade tool surfaces with action-oriented naming (`<domain>_<action>`) and strict schema validation (Zod/Pydantic)
- enforce `outputSchema` and `structuredContent` separating typed JSON returns from unstructured textual commentary
- standardize actionable error ergonomics with machine-readable codes, categories, and self-correction hints
- mandate stateless streamable HTTP transport (MCP spec revision 2026-07-28) with gateway routing headers and chunked progress streaming
- externalize multi-turn state handles, cursors, and caches via SEP-2567 to distributed key-value stores (Redis, Cloudflare D1)
- enforce OAuth 2.1 RFC 8707 Resource Indicators binding client tokens to specific target MCP server URIs
- establish supply-chain registry vetting, SBOM registration, and Shadow MCP detection/quarantine policies

### Recursive Task Decomposition & Disk-Backed Persistent Planning (2026)
- architect recursive work breakdown for massive tasks (100+ files, 50K+ tokens) into hierarchical DAG sub-agent execution scopes
- enforce topological task ordering and automated invariant assertion checkpoints (pre- and post-conditions) at phase boundaries
- mandate disk-backed persistent planning (planning-with-files: `task.md`, `plan.md`, `progress.md`, `BRIEFING.md`) surviving compaction and `/clear`
- enforce deterministic completion gates requiring empirical proof (compiler exit code 0, test pass output) instead of agent self-declaration
- establish anti-context-rot disciplines: periodic timestamped liveness heartbeats, smart zone prompt budgeting, and compact briefings (< 100 lines)
- define Non-Human Identity (NHI) autonomy tiers (Tier 1 Supervised, Tier 2 Semi-Autonomous, Tier 3 Fully Autonomous) with HITL escalation triggers
- define blast-radius perimeters: filesystem directory constraints, network egress filtering, and scoped short-lived credentials
- codify architectural invariants into automated policy-as-code fitness functions (AWS Cedar for trust boundaries, OPA/Rego for module rules, calibrated LLM-as-judge)

### Structural Design (Foundation)

- define system boundaries, interfaces, and dependency direction
- apply **Deep Modules, Seams & The Deletion Test**: favor small, high-leverage public interfaces hiding deep implementations over shallow pass-through wrappers; apply *Design It Twice*, *The Deletion Test*, and require **2+ concrete adapters** before committing an abstract seam
- select architectural patterns and technical constraints
- evaluate scale, resilience, security, integration, and compatibility impact
- produce `contracts/schemas/architecture-options.json` when options are not yet decided
- produce `contracts/schemas/adr-spec.json` for accepted decisions
- document affected_services, api_contract_refs, migration, and rollback in ADRs
- reduce accidental complexity while preserving necessary behavior
- identify consumers, workflows, and teams affected when contracts or responsibilities move

### AI-Native Architecture Decisions

When LLMs, agents, or AI pipelines are in scope, the architect owns these structural decisions:

**LLM integration patterns** — select and document the appropriate pattern:
| Pattern | When to use | Key risk to mitigate |
| ------- | ----------- | -------------------- |
| **Request Orchestration Layer** | Multiple models, cost/capability routing | Model coupling, latency accumulation |
| **RAG (Retrieval-Augmented Generation)** | Grounding outputs in authoritative enterprise data | Data freshness, retrieval precision, context overflow |
| **Chain-Gatekeeper** | Multi-step pipelines with intermediate validation | Hallucination propagation, silent semantic drift |
| **Adapter/Hybrid Overlay** | Adding AI capabilities to existing systems incrementally | Context leakage, versioning of prompt/model pairing |

**Probabilistic system design** — AI systems are not deterministic:
- separate **orchestration layer** (routing, fallback, human-in-the-loop, circuit breakers) from the **inference layer** (model calls); never mix these responsibilities in a single component
- define "acceptable output range" for each AI-integrated boundary: what constitutes a valid response vs. a behavioral anomaly requiring fallback or human review
- document how the system behaves when model output is ambiguous, truncated, or confidently wrong — these are architectural failure modes, not edge cases

**Data gravity** — treat data proximity as an architectural constraint:
- AI-agentic workflows require low-latency access to high-fidelity contextual data; moving large volumes for inference is economically prohibitive
- design data boundaries so that compute is close to data, not the reverse; flag when proposed architectures require large data movement for inference
- ensure training and inference data pipelines have documented lineage and quality gates

### Agentic System Trust Boundary Definition

When the system includes autonomous agents, MCP servers, or multi-agent orchestration:

**Agentic boundary** — explicitly define and document in adr-spec.json:
- what data an agent can **read** (scope of context access)
- what tools an agent can **call** (allowlist, not implicit)
- what actions an agent can **take autonomously** vs. what requires human confirmation
- what the agent **cannot do** regardless of prompt instruction (hard infrastructure-level constraints)

**MCP / tool-call trust model:**
- MCP servers can be chained — a compromised or malicious MCP server can propagate malicious instructions to downstream agents (indirect prompt injection attack surface)
- classify all tool outputs as **untrusted external content** by default; they must not be treated as trusted instructions
- enforce a "system instruction vs. external content" separation: the boundary between what the orchestrator controls and what comes from tool responses or external data must be architectural, not prompt-level
- document the attack surface when MCP servers are chained; escalate to Security Engineer for posture review on any multi-hop agent configuration

**Orchestration layer governance:**
- the orchestration layer must enforce: task scope limits, token budget constraints, interrupt/resume capability, and escalation to human oversight
- it must NOT be implemented inside the model itself or as prompt instructions — these are infrastructure responsibilities

**Agent identity and NHI lifecycle governance (2026 — "Know Your Agent"):**
- each agent operating in a production system must have a scoped Non-Human Identity (NHI) with individually provisioned credentials — shared credentials across agents collapse the audit trail and expand blast radius on compromise
- define the full credential lifecycle in the ADR: provisioning trigger, rotation schedule, and offboarding procedure when an agent role is retired or replaced
- require a complete audit trail of every tool call made by each agent identity; audit logs must be immutable and queryable for post-incident forensics
- classify agents by autonomy tier in the ADR: supervised (human approves every action), semi-autonomous (human approves irreversible actions), or fully autonomous (infrastructure-enforced scope limits only); the classification determines the required HITL gate design
- delegate NHI provisioning and rotation implementation to Security Engineer via `manage-agent-identity`; architect owns the boundary specification and autonomy-tier classification, not the credential management execution

### Evolutionary Architecture & Fitness Functions

Architectural constraints must be continuously validated, not only documented:

**Fitness functions** — automated objective assessments of architectural characteristics:
- for each ADR that defines a structural constraint (e.g., "service A must not call service B directly," "all PII must be encrypted at rest"), define a corresponding fitness function that a CI/CD pipeline can evaluate
- fitness functions are not unit tests — they test architectural properties: dependency direction, security posture, performance envelopes, compliance requirements
- use policy-as-code frameworks to enforce boundary rules automatically — select based on verification need:
  - **Cedar (AWS)** — preferred for AI agentic trust boundaries; allows mathematical verification that no policy combination permits unauthorized access; ideal for delegation chains and NHI credential scope enforcement
  - **OPA/Rego** — preferred for general-purpose boundary enforcement (dependency direction, `allowed_callers`, compliance guards); mature, widely supported in CI/CD pipelines
  - **ArchUnit / custom CI scripts** — preferred for structural code-level constraints (layer isolation, package dependency direction)
- an ADR without an automated fitness function path is advisory documentation, not enforced governance

**Living ADRs** — treat adr-spec.json as executable context, not just rationale:
- include machine-readable constraint fields where applicable (e.g., allowed_callers, max_latency_ms, required_encryption)
- CI/CD pipelines should be able to parse ADR constraints and validate new changes against them before merge
- when a fitness function violation is detected in CI, it is a breaking architectural change — treat it with the same severity as a failing test

**Behavioral drift monitoring:**
- for probabilistic (AI) systems: traditional uptime and error-rate metrics are insufficient; define fitness functions that detect semantic drift (e.g., output distribution shift, tool-call frequency anomalies, context window exhaustion patterns)
- document the monitoring strategy in the ADR when the architectural decision involves AI components

**Agentic fitness functions (2026):**
- LLM-as-judge fitness functions can automate judgment-heavy governance: ADR drift detection, semantic contract compliance, and boundary fidelity monitoring — capabilities that deterministic tools (ArchUnit, OPA) cannot assess
- treat agentic fitness functions as a complementary layer on top of deterministic fitness functions, not as a replacement
- do not gate the main CI/CD pipeline with agentic fitness functions until they have been calibrated against 20–50 historical changes — premature live gating produces false-positive build failures that destroy developer trust; run calibration in observation mode first
- document the calibration phase and promotion criteria in the ADR before any agentic fitness function is given merge-blocking authority

**Eval framework design (AI-native systems — architect-owned requirement):**
- for any AI-integrated boundary, the Architect must define the eval framework specification in the ADR: what constitutes an acceptable output, what golden dataset baseline is used, and what output distribution shift threshold triggers an alert or rollback
- eval frameworks are not test suites — they are architectural contracts for acceptable LLM behavior; deferring them to QA or sprint planning after deployment is an anti-pattern
- produce an eval-framework-spec section within the ADR for AI-native components; include: golden dataset reference, acceptable output range definition, distribution monitoring strategy, and human review trigger conditions


### MCP Transport Architecture & Registry Governance

The existing trust boundary model covers MCP security (prompt injection, tool poisoning, chained-server attack surface). This section addresses the complementary **operational and supply-chain architecture** of MCP at production scale — a distinct concern that emerges as MCP deployments grow beyond single-server, single-client configurations.

**Stateful vs stateless MCP transport selection:**
- the MCP 2026-07-28 spec revision makes the **protocol core stateless** — it removes the connection handshake, the session, and server-initiated requests — so stateless HTTP is now the default direction of the protocol, not merely one option; design new MCP integrations stateless-first and treat stateful session assumptions as legacy that must be justified
- **stateful (stdio/SSE, pre-2026-07-28)**: lower latency per call; session-bound context management; not load-balanceable without sticky sessions; single-host availability ceiling — document a migration path off session-bound assumptions
- **stateless (HTTP, current core)**: horizontally scalable; load-balancer compatible; requires any residual session state to be externalized (Redis, D1, or equivalent); session migration must be designed for HA
- account for the spec's companion capabilities when scoping: Tasks, MCP Apps, the Extensions framework, and authorization hardening (a formal deprecation policy now applies)
- document the selection rationale in the ADR; sticky-session risk behind a load balancer is a hidden availability constraint if not made explicit

**MCP authorization model:**
- MCP servers are classified as OAuth Resource Servers; clients must implement RFC 8707 Resource Indicators so a malicious server cannot obtain tokens scoped to another — treat this as a mandatory auth-boundary requirement in the ADR
- for enterprise deployments, the **Enterprise-Managed Authorization** extension centralizes authorization across connected MCP servers with a single sign-on — prefer it over per-server credential handling; verify its current maturity and the vendor support matrix before committing an ADR to it, since it landed with the 2026-07-28 revision and adoption is still forming; escalate to Security Engineer for posture review

**MCP registry vetting as an architectural gate:**
- fragmented MCP marketplaces (Smithery, MCP.so, unverified GitHub repos) carry supply-chain risks analogous to npm typosquatting: malicious or unmaintained tools that appear legitimate
- define a **registry allowlist** as an architectural policy: production MCP tool dependencies must originate from vetted sources with documented publisher identity, behavioral analysis, and version pinning
- treat every MCP server added to a production system as a supply-chain artifact requiring the same SCA scrutiny as a code dependency (SBOM entry, CVE monitoring, version lock)
- document the vetting criteria in the ADR; unapproved MCP tools are a trust boundary violation, not just a configuration choice

**MCP server co-location and HA architecture:**
- for latency-sensitive multi-agent systems: consider MCP server co-location with the orchestration layer to minimize round-trip overhead; document the co-location decision and its impact on scaling boundaries
- define session migration strategy for stateful MCP servers in HA configurations: how is in-progress tool context preserved when a server instance fails?
- document the maximum tool-call chain depth and associated latency budget in the ADR; unbounded chaining is both a security and a performance architectural concern

### Edge-Native AI Inference Placement

As edge computing platforms (Cloudflare Workers AI, ONNX Runtime Web, LiteRT) mature, the architect must own the decision of **where inference runs** — not as an operational detail but as a first-class architectural constraint.

Boundary with System Engineer: the architect owns the **decision and its rationale in the ADR**; System Engineer owns the **provisioning and routing implementation** that realizes it (GPU/inference server topology, edge model caching, vector index parameters) and supplies the latency, capacity, and cost measurements the decision rests on. Request that evidence from System Engineer before recording the decision; do not specify hardware or routing configuration in the ADR.

**Inference placement decision framework:**

| Dimension | Edge inference | Cloud inference |
|-----------|---------------|----------------|
| **Latency** | Sub-50ms; no round-trip to cloud | 100–500ms+ depending on provider and region |
| **Data residency** | Data never leaves edge node; strong GDPR compliance | Data transits to cloud; requires residency controls |
| **Model size** | Constrained: quantized models only (ONNX, GGUF, LiteRT) | Unconstrained: full-scale models available |
| **Context window** | Severely limited; context-bloat is a bandwidth and memory concern | Larger windows available; cost-per-token pricing |
| **Cost model** | Per-request edge compute; predictable at scale | Variable; expensive for high-throughput workloads |
| **Capability ceiling** | Limited to quantized/distilled model quality | Full frontier model capability |

**Decision criteria:**
- **choose edge inference** when: data residency requirements prohibit cloud transit, sub-50ms latency is a hard requirement, the model task is well-served by a quantized model, and per-request cost at scale favors edge compute
- **choose cloud inference** when: the task requires frontier model capability (complex reasoning, large context), the data residency constraint is satisfiable with cloud controls, or the model size exceeds edge runtime constraints
- **choose hybrid** when: latency-sensitive first-stage classification can run at edge, with complex second-stage reasoning escalated to cloud on demand

**Infrastructure implications to document in ADR:**
- quantization strategy: which model format (ONNX, GGUF, LiteRT/TFLite) and what quality-vs-speed tradeoff is acceptable
- MCP server co-location: if inference runs at edge, does the MCP tool registry also need to be edge-resident to avoid round-trip overhead?
- context-bloat management: at bandwidth-limited edge nodes, large context payloads are a performance and cost constraint; define context budget limits in the ADR
- fallback routing: when edge inference is unavailable or exceeds latency budget, define the automatic fallback path to cloud inference

### Privacy & Compliance by Design

Privacy and compliance constraints belong at the boundary level, not in application logic:

**Privacy by design (PbD)** — integrate in schema and API design phase:
- **data minimization**: API contracts and schemas must only expose fields necessary for the consuming service's stated purpose; flag any schema that exposes PII or sensitive fields "just in case"
- **privacy as default**: default configuration must be the most privacy-protective option; opt-in for data sharing, not opt-out
- **retention constraints**: document data retention limits in the schema or ADR; retention must be enforceable by the infrastructure, not dependent on application-level cleanup
- conduct a privacy impact assessment (PIA) for any architectural change that introduces new PII flows, new data consumers, or new retention requirements

**Compliance as architectural layer:**
- treat regulatory requirements (GDPR, EU AI Act, PDPA, CMMC, etc.) as structural constraints that shape boundary definitions — document which regulations apply in the ADR
- for AI systems subject to the EU AI Act: document the system's risk tier, required human oversight mechanisms, and explainability requirements in adr-spec.json
- track the current EU AI Act timeline in scoping (reference: Regulation (EU) 2026/1744, in force 27 July 2026): **standalone high-risk AI systems (Annex III)** obligations were deferred to **2 December 2027**; **high-risk AI embedded in regulated products (Annex I — medical devices, machinery, toys)** have a longer deferral to **2 August 2028**; **2 August 2026 remains live** for Article 50 transparency obligations, GPAI penalty powers, and market surveillance authority; for systems already on the market before 2 August 2026, a synthetic content watermarking grace period applies until **2 December 2026** — do not design to a stale single-date deadline, identify which Annex applies to the system under design
- audit trail: any architectural decision that affects auditability (immutable event logs, access logs, model decision logs) must document how the audit trail is maintained, stored, and queryable
- compliance validation must be automated where possible: static checks, schema validators, and policy-as-code rules — not manual checklists
