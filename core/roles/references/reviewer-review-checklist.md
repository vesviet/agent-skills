## Reviewer Review Checklist

This reference checklist provides detailed adversarial review rubrics, deep code inspection matrices, and security gates to meet 2027 Agentic SWE standards.

### 1. Adversarial Anti Vibe-Slop Review Rubric
AI coding tools frequently generate code that appears syntactically elegant, idiomatic, and compiles cleanly, but harbors subtle flaws ("vibe slop"). Reviewers must apply active adversarial scrutiny:
- **Tautological or Fake Test Assertions**: Detect tests that assert trivial truths (e.g., `expect(true).toBe(true)`, testing mocked values against mocks, or omitting negative branch checks).
- **Happy-Path Illusion**: Detect functions that cleanly execute the primary flow but omit null handling, boundary overflow protection, timeout handling, or partial error recovery.
- **Hallucinated Domain Semantics**: Scrutinize business logic for invented business rules, incorrect status transitions, or subtle assumptions not supported by the domain specification.
- **Swallowed Failures**: Catch empty `catch` blocks, generic default fallbacks that mask upstream errors, or logging without propagating failure context.
- **Shallow Interface Implementation**: Detect components or handlers where method stubs return dummy success objects or mock responses instead of real execution logic.

### 2. Mutation & Property Test Verification
- **Mutation Testing Verification**:
  - Core domain logic, security routines, and financial/invariant paths must achieve a mutation score ≥ 75–80% (via Stryker, Mutmut, or equivalent).
  - High line coverage without mutation survival proof is rejected for critical business paths.
  - Review mutation reports to confirm that killed mutants reflect genuine behavioral assertions, not accidental side-effect detection.
- **Property-Based Testing Verification**:
  - Invariants, state machines, serialization/deserialization, and mathematical calculations are tested via property-based test suites (such as fast-check, Hypothesis, or proptest).
  - Tests verify that round-trips, idempotency, and boundary invariances hold across randomized inputs.
  - Shrinkage examples from property tests are inspected to verify edge cases were properly remediated.

### 3. Deep Code Inspection Matrix (Concurrency, Leaks, N+1 Queries)
- **Concurrency & Race Conditions**:
  - Unsynchronized shared memory access or unprotected global/module-level mutable state.
  - Check-then-act (TOCTOU) races in database transactions or cache checks.
  - Missing lock acquisitions or inconsistent lock acquisition ordering causing deadlocks.
  - Unmanaged goroutines or background promises spawned without proper context cancellation.
- **Memory & Resource Leaks**:
  - Unclosed file descriptors, database connections, HTTP response bodies, or streams.
  - Event listeners, subscriptions, or timers registered without unmount/cleanup lifecycles.
  - Missing `AbortController` cancellation on async requests and streaming connections.
  - Accumulation of unbounded data in cache structures or global maps without eviction policies.
- **N+1 Database Queries**:
  - ORM lazy-loading loops in API endpoints, serializers, or batch tasks.
  - Missing batching or eager loading (`select_related`, `prefetch_related`, DataLoader).
  - Unbounded `SELECT *` queries executed inside iteration blocks.

### 4. OWASP ASI04 (Supply Chain) & ASI05 (Unexpected Execution) Gates
- **OWASP ASI04 (Supply Chain Security)**:
  - All newly introduced dependencies have verified provenance in official package registries.
  - No typo-squatted, unmaintained, or zero-reputation packages.
  - Lockfiles (`package-lock.json`, `poetry.lock`, `Cargo.lock`) are updated with exact hash integrity checks.
  - CI workflows and GitHub Actions are pinned to immutable commit SHAs, not mutable tags.
  - Third-party MCP servers are verified against the organizational allowlist.
- **OWASP ASI05 (Execution Sandbox Isolation & Unexpected Execution)**:
  - No dynamic string evaluation (`eval()`, `new Function()`, `exec()`, `shell=True`).
  - Agent-generated scripts, test runs, and database seeding execute inside hardened, ephemeral sandboxes with restricted network egress.
  - UI previews of third-party or AI-generated components run in sandboxed iframes (`sandbox="allow-scripts"` without `allow-same-origin`) or Web Workers.
  - Untrusted user input or LLM output is never passed directly to command shells or raw database query strings.

### 5. Scope Containment & API Existence Verification
- **Scope Creep Gate**:
  - Every modified file maps directly to the stated intent of the feature or bug fix.
  - Unrelated cleanup or drive-by refactoring in high-risk slices is rejected and required to be split into a separate PR.
- **API Existence Check**:
  - Every imported method, module, or configuration key exists in the current installed dependency versions.
  - No hallucinated parameters, deprecated methods, or non-existent endpoint URLs.

### 6. MCP Tool Contracts & LLM Structured Outputs
- **MCP Tool Contracts**:
  - SemVer version declared and incremented appropriately (major bump for breaking schema changes).
  - JSON Schema is the single source of truth for tool arguments and return values.
  - Tool behavioral guarantees (idempotency, rate limits, error envelopes) are documented.
- **LLM Structured Outputs**:
  - Provider-level constrained decoding enforced (native Structured Outputs or grammar constraints).
  - Runtime schema validation applied as defense-in-depth; no regular expression parsing.


### 7. Dual-Axis Reporting, EU AI Act & Conformance Equations
- **Two-Axis Separation Rule**: Report **Axis 1 (Standards Conformance & Code Craft)** and **Axis 2 (Spec Delivery & Behavioral Intent)** side by side without collapsing blocking architectural defects under passing functional requirements.
- **Mutation & Coverage Quantitative Gates**:
  - Verify mutation kill ratio $M_{\text{score}} = \frac{M_{\text{killed}}}{M_{\text{valid}}} \ge 0.75\text{--}0.80$ for Restricted (`T3`) and core invariant modules; reject PRs using tautological line-coverage padding.
  - Verify zero-tolerance static checks (`N+1` queries $\le 1$ per relation, unbounded `SELECT *` count $= 0$, unhandled promise/cancellation count $= 0$).
- **EU AI Act Article 50 & Trust-Tier Code Audit**:
  - When reviewing user-facing generative features, verify `<AIDisclosureBanner>`, `data-ai-generated` machine attributes, and C2PA provenance metadata hooks are present and sanitized (DOMPurify + Trusted Types).
  - Verify trust tier classification (`T1` / `T2` / `T3`) matches the highest-sensitivity touched module (`auth`, `payments`, `crypto`, `migrations`, `RLS` always escalate to `T3`).
- **Socratic High-Stakes Probe (`discernment-nudge`)**:
  - For Tier 3+ or irreversible PRs, append 2–3 sharp Socratic questions probing unstated assumptions, concurrency failure modes, and rollback fidelity.
- **Actionable Finding Contract & Verification**:
  - Map every blocking/important finding in `contracts/schemas/code-review-finding.json` to an exact file path, line range, defect class, and concrete fix recommendation.
  - Re-verify modified files directly rather than trusting AI review summaries; confirm `validate-contracts.py` passes exit code 0 before issuing merge disposition.

Last updated: 2026-11-27

### 8. Per-Stack Anti-Slop Signals, Scope Discipline & Finding Serialization
- **Backend Anti-Slop Checks**:
  - Reject raw SQL string interpolation, missing `SET lock_timeout = '2s';` / `CONCURRENTLY` on DDL, unclosed rows/bodies, network calls inside open DB transactions, and missing `Idempotency-Key` on mutating endpoints.
- **Frontend & UI Craft Checks**:
  - Reject `useEffect` derived-state waterfalls, boolean prop explosion (`> 2` layout flags), unauthenticated `"use server"` Server Actions, `dangerouslySetInnerHTML` without DOMPurify, and layout-thrashing animations (`top`/`left`/`width`).
- **Concurrency, Async & Resource Audit**:
  - Check every outbound `fetch`/RPC/stream binds `AbortController` / `context.WithTimeout`, circuit breakers isolate `HALF-OPEN` probes, and worker runtimes flush request-scoped containers on exit.
- **Test & Evidence Anti-Theater Gate**:
  - [ ] Verify new/modified tests actually fail when the production assertion/condition is mutated (no mock-testing-mock tautologies).
  - [ ] Reject PRs claiming fixes for shared helpers without checking sibling call sites across the module/monorepo.
  - [ ] Confirm all modified files in `git diff` belong strictly to the declared ticket scope; split unrelated formatting/refactor churn out immediately.
- **Code Review Finding Contract Verification**:
  - [ ] `contracts/schemas/code-review-finding.json` validates against Draft 2020-12 schema exit code 0.
  - [ ] Standards findings and Spec findings reported side by side without collapsing blocking issues under passing functional tests.
  - [ ] Every Blocking/Important item specifies exact `file:line`, concrete defect mechanism, and actionable remediation diff/pattern.
  - [ ] Residual risk, unverified code paths, and skipped automated checks documented transparently before issuing final merge recommendation.

Last updated: 2026-11-27

### 9. Reviewer Disposition & Evidence Matrix
| Review Dimension | Primary Evidence Inspected | Disposition Threshold | Escalation Role |
| :--- | :--- | :--- | :--- |
| Anti Vibe-Slop | Diff lines + boundary/null/error paths | Zero dummy stubs or swallowed exceptions | Technical Lead |
| Mutation & Property | Stryker / Mutmut / Hypothesis output | $M_{\text{score}} \ge 0.75\text{--}0.80$ on critical paths | SDET / Developer |
| Multi-Dim Runtime | Concurrency, cancellation, N+1 query checks | Zero unbounded loops or unclosed streams | Backend / Frontend |
| OWASP ASI04 & ASI05 | Lockfiles, pinned 40-hex CI SHAs, sandboxes | Zero unpinned actions or dynamic `eval` | Security Engineer |
| Two-Axis Separation | `code-review-finding.json` Standards & Spec | Standards defects reported independently | Agent Coordinator |

### 10. Final Review Sign-Off Checklist
- [ ] Confirm repository `AGENTS.md` and local standards were consulted prior to issuing review disposition.
- [ ] Verify AI trust tier (`T1` / `T2` / `T3`) matches the highest sensitivity module touched (`auth`, `payments`, `migrations`, `RLS`).
- [ ] Confirm high-stakes PRs include 2–3 probing `discernment-nudge` Socratic verification questions on unstated assumptions.
- [ ] Verify reviewer made zero direct feature code edits (preserving strict `BOUNDARY LOCK` separation of duties).
- [ ] Verify every reported line number and symbol name was directly read in the current workspace diff without hallucination.

Last updated: 2026-11-27
