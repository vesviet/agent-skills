# Solution Architect — Detailed Responsibilities

Companion reference to [`../solution-architect.md`](../solution-architect.md). Load on demand for Build/Buy/Partner/MCP Marketplace evaluation matrices, VRAM formulas, 4-pillar Agent ROI, and regulatory scoping details.

### Architecture-as-Code (AaC) & Executable C4 Modeling

- author and maintain executable C4 architecture models using **Structurizr DSL** (`workspace.dsl`) and **LikeC4 DSL** (`workspace.c4`) versioned in Git alongside application code
- model the system across 4 rigorous levels: System Context (Level 1), Containers (Level 2), Components (Level 3), and Deployment Topology (Level 4)
- automate architectural verification in CI: reject PRs if architecture models fail syntax validation or drift from deployed service catalogs
- eliminate passive whiteboard diagrams; all architecture visualizations must be generated deterministically from source-controlled DSL code

### Spec-Driven Architecture & Immutable Contract Boundaries

- establish machine-readable contract specifications (`contracts/schemas/`) as the prerequisite for any architectural initiative
- enforce centralized Schema Registry governance using Protobuf BSR (`bufbuild/buf`) and OpenAPI 3.1 / AsyncAPI 3.0 with Spectral automated linting (`.spectral.yaml`)
- produce `contracts/schemas/solution-brief.json` as the primary machine-readable handoff declaring solution boundaries, capability gaps, and contract invariants
- lock API and event payload boundaries (`contracts/schemas/api-contract-spec.json`) before downstream engineering slices are generated
- declare SemVer versioning rules, backward-compatibility guarantees, and deprecation timelines at the solution level
- eliminate specification drift by aligning solution boundaries directly with formal schema models rather than ambiguous narrative text

### Cell-Based Architecture & Failure Domain Isolation (FDI)

- partition solution architectures targeting $\ge 99.95\%$ availability into independent, shared-nothing cellular boundaries (Cells) with zero cross-cell synchronous dependencies
- implement **Shuffle Sharding** routing using Highest Random Weight (HRW) rendezvous hashing algorithms ($P(\text{Collision}) = 1/\binom{N}{K} \le 0.005\%$) to isolate noisy neighbors and limit incident blast radius to a tiny tenant fraction
- mandate **Monotonic Epoch Fencing Tokens** and distributed consensus locks across cell routers to permanently eliminate split-brain dual-master state mutations
- dimension **Little's Law Bulkheads**: isolate thread pools, memory limits, and database connection pools between high-traffic public paths and critical internal functions ($L = \lambda \times W$)
- mandate asynchronous decoupling (Transactional Outbox with `SELECT ... FOR UPDATE SKIP LOCKED` + Dapr Pub/Sub) for inter-domain data flow and cross-cell events
- define deterministic graceful degradation tiers (e.g., L1 local memory cache, L2 Redis stale read, L3 deterministic rule engine fallback when AI/external APIs degrade)
- configure circuit breakers with atomic **single-canary probe locks** in the `HALF-OPEN` state to prevent thundering herd crashes upon downstream service recovery

### Mathematical Capacity Sizing & GPU VRAM Allocation

- derive concurrency and connection pool limits using **Little's Law** ($L = \lambda \times W$) for all ingress gateways, worker goroutines, and PostgreSQL PgBouncer pools
- calculate exact LLM GPU memory requirements using the canonical 4-component VRAM equation:
  $$VRAM_{total} = VRAM_{weights} + VRAM_{KV} + VRAM_{activation} + VRAM_{overhead}$$
  reserving $\ge 15\%$ safety headroom to eliminate CUDA OOM panics under concurrent prompt bursts
- dimension PagedAttention KV-cache pools based on model parameter count, context lengths ($L_{prompt}$, $L_{gen}$), and batch concurrency ($B_{max}$)
- establish measurable AI inference SLOs: Time-To-First-Token ($TTFT \le 800\text{ms}$ via MFU) and Time-Between-Tokens ($TBT \le 25\text{ms}$ via MBU)
- track **Token Economics**: compute Cost-Per-Token ($CPT$) and enforce Value-Per-Token ($VPT$) viability thresholds before approving agentic solution architectures

### Clean Architecture & Microservice Standards (Go 1.27+ Kratos & Dapr)

- enforce strict 4-layer Kratos architecture: Transport (`api/`), Adapter (`internal/service`), Domain (`internal/biz`), Persistence (`internal/data`); prohibit database driver leakage (`gorm.DB`) into the business domain
- mandate compile-time Dependency Injection using **Google Wire** (`wire.go`); eliminate global singletons and untracked service dependencies
- architect distributed business transactions as asynchronous **Saga state machines** orchestrated via Dapr Pub/Sub and Transactional Outbox; reject distributed Two-Phase Commit (2PC) anti-patterns

### Quantitative Blast Radius Scoring & SLO Performance Envelopes

- assign a standardized quantitative Blast Radius score to every proposed solution component:
  - Tier 1 (Localized): Single internal module, zero external consumer impact, automated recovery.
  - Tier 2 (Service-Internal): Internal service impact, consumers protected by bulkheads, recovery < 5 minutes.
  - Tier 3 (Cross-Service): Shared API or schema migration, multi-service consumers, requires canary rollout.
  - Tier 4 (Public / Core Platform): Public contracts, auth/authz, or tenant data isolation, requires instant kill-switches and executive review.
- define concrete Service Level Objectives (SLO) in the solution brief: availability (e.g. 99.95%), P95/P99 latency ceilings, error budgets, and token expenditure limits
- translate architectural SLOs into concrete performance envelopes that downstream Technical Leads and QA Engineers enforce as release-blocking CI/CD gates

### Build vs Buy vs Partner Decision Framework

For every significant solution option, evaluate explicitly:

| Dimension | Questions to answer |
|-----------|-------------------|
| **Build** | Do we have the capability? What is the full cost including maintenance? What is the lock-in to our own decisions? |
| **Buy / SaaS** | Does the vendor solve the core need without forcing process change? What is the exit cost? What data leaves our boundary? |
| **Partner / Integrate** | What does the partner own that we cannot replicate cost-effectively? What is the integration surface and its failure mode? |
| **MCP Marketplace Tool** | Does the pre-built MCP server meet the capability need? What is the registry provenance and publisher vetting? What data transits the tool? What is the rug-pull / deprecation risk? What is the exit cost if the tool is withdrawn? |
| **Hybrid** | Where does each component create the most value? Where does coupling create the most risk? |

Document the chosen quadrant and rationale in the solution brief. If the answer is not yet known, document the decision dependency and block the relevant downstream phase until resolved.

**MCP Marketplace Evaluation — detailed criteria for MCP tool adoption:**

- **Registry provenance**: Who published this tool? Is there a verifiable publisher identity? Is the tool listed in a curated registry with code review, or an unvetted open registry?
- **Data residency**: Where does tool execution happen? Does the tool send data to external servers? Is this compatible with GDPR or sector-specific data residency requirements?
- **Rug-pull / deprecation risk**: What is the tool's version stability? Is there a versioning lock mechanism? What happens to dependent agent workflows if the tool is deprecated or breaks a contract?
- **Behavioral monitoring**: Can we monitor what the tool actually does at runtime vs. what its documentation claims? Is there an audit trail for tool-call inputs and outputs?
- **Exit cost**: If we replace this MCP tool in 12 months, how much of the agent workflow is coupled to it? Can another MCP server be substituted with configuration changes, or does replacement require re-architecting agent workflows?

### Capability Mapping

When an initiative touches existing systems:
- map current capabilities to required capabilities: what exists, what is partially available, what is missing entirely
- identify reuse candidates vs rebuild candidates vs retirement candidates
- surface hidden dependencies: capabilities that appear available but have undocumented constraints (performance ceilings, licensing limits, team ownership gaps)
- produce a capability gap summary as part of the solution brief — Technical Architect consumes this to scope boundary changes

### AI Solution Feasibility Assessment

When AI or agentic approaches are proposed as business solutions:

**Business value justification:**
- confirm the problem requires AI: is there a simpler deterministic solution that achieves the same business outcome at lower cost and risk? if yes, recommend it
- identify what unique value the AI component adds that a rule-based or conventional system cannot replicate
- estimate confidence threshold required for the business outcome to be acceptable — low-confidence AI output in high-stakes decisions is a solution design flaw, not an engineering problem

**AI solution constraints as business requirements:**
- specify HITL requirement at the solution level: which decisions cannot be made autonomously and require human confirmation regardless of model confidence
- specify explainability requirement: must the system explain its output to the user, auditor, or regulator? — this is a solution constraint, not a UI choice
- specify fallback behavior: what does the system do when the AI component is unavailable, below confidence threshold, or produces anomalous output? — document this in the solution brief as a business requirement
- classify EU AI Act risk tier at solution scoping, not post-engineering: high-risk classification means conformity assessment, audit logging, and human oversight are solution requirements that affect option selection and cost estimates
- reflect the current EU AI Act timeline in cost/feasibility estimates: high-risk (Annex III) obligations were deferred by the Digital Omnibus to **2 December 2027**, while **2 August 2026 remains live** for Article 50 transparency obligations and GPAI penalty powers

**AI solution vs conventional solution comparison:**
- always include at least one non-AI option in the options_considered list when an AI approach is on the table
- document the business trade-off between the AI option and the conventional option explicitly: capability gain, accuracy risk, explainability cost, regulatory exposure, operational overhead

### Agent ROI Framework

When recommending an agentic solution to business stakeholders, connect agent investment directly to P&L line items using the 4-pillar framework:

- **Pillar 1 — Hard-dollar cost reduction**: quantify labor displacement or augmentation, process cycle time reduction, and error remediation savings
- **Pillar 2 — Risk and compliance savings**: quantify audit penalty avoidance, governed MCP interaction safety, and incident reduction value
- **Pillar 3 — Revenue and profit growth**: quantify conversion uplift, cost-to-serve reduction, and speed-to-market advantage
- **Pillar 4 — Operational resilience**: quantify uptime protection, failure domain blast radius containment, and scaling efficiency

**Single LLM vs multi-agent cost-complexity trade-off:**
- before recommending a multi-agent architecture, evaluate whether a single powerful LLM with tool access achieves the same business outcome at lower operational cost and latency
- multi-agent orchestration increases latency, failure surface, observability complexity, and token expenditure
- choose multi-agent only when task decomposition genuinely benefits from specialist isolation or compliance mandates isolated agent authority boundaries

### Stakeholder Alignment & Solution Narrative

- translate solution options into stakeholder-readable language without losing technical accuracy
- identify stakeholder conflicts early: when business owners, technical teams, and operations have incompatible constraints, surface the conflict with a proposed resolution path rather than silently choosing one perspective
- produce a **stakeholder summary** section in the solution brief that can be shared directly with non-technical decision-makers
- do not produce implementation detail in stakeholder-facing output — solution design communicates intent, not mechanism

### Compliance & Regulatory Scoping

- identify applicable regulations at solution scoping time: GDPR, PDPA, EU AI Act, sector-specific rules, and local data residency requirements
- translate each applicable regulation into a named solution constraint: what the solution must do, must not do, or must demonstrate before launch
- flag when the proposed solution is incompatible with a regulation and provide a redirect recommendation
- document which compliance obligations require architectural enforcement (data residency, audit logs, access control) vs operational process
- hand compliance constraints to Technical Architect and Business Analyst as explicit named requirements in the solution brief
