# Six Formal Properties, Explicit-State Checking & Ledger Specification

## 1. The Six Property Classes

Every cohesive domain block defines concrete, falsifiable assertions across six orthogonal dimensions:

| Property | Definition | Falsification Criterion |
|---|---|---|
| **State** | JSON-serializable state schema & deterministic `init()` | Non-deterministic field or missing initial invariant |
| **Transitions** | Pure domain transition functions `(state, param) -> next_state` | Unhandled side effect or non-pure external I/O |
| **Preconditions (`pre`)** | Predicate governing legal invocation | Code accepts where `pre` is false OR rejects where `pre` is true |
| **Postconditions (`post`)** | Predicate over `(before, param, after)` | Returned state violates delta/conservation relation |
| **Invariants** | State safety predicate held across every reachable node | Any reachable state produces `invariant(state) == False` |
| **Liveness** | Temporal progress `from(s) ~> eventually to(s')` | Sink SCC or deadlock from which `to` is unreachable (under strong fairness) |

## 2. Explicit-State BFS Verification Semantics

1. Initialize queue with `init()` hashed via canonical JSON (`json.dumps(..., sort_keys=True)`).
2. On each popped state `s`, test every invariant first; then for each `(action, param)`:
   - Evaluate `allowed = action.pre(s, param)`.
   - Invoke real domain function `action.apply(s, param)` capturing accepted `next_state` or refused exception.
   - Fail immediately on **guard disagreement** (`allowed != accepted`).
   - On accepted transitions, evaluate `action.post(s, param, next_state)`.
   - Enqueue unseen `next_state`. Follow `guard` mismatches marked `!` if desired so invariants still inspect what the implementation actually reachable-checks.
3. **Deadlock Check**: Any reachable state with zero enabled outgoing transitions that is NOT declared in `terminal(s)` fails as a deadlock.
4. **Liveness Evaluation (`exhaustive` only)**:
   - Under **strong fairness**, check whether every state satisfying `from(s)` can still reach at least one state satisfying `to(s')` along enabled transitions in the full reachable graph.
   - If `visited >= max_states` (truncated search), exploration mode is **`bounded`**, and every liveness line MUST report **`not_decided`**.

## 3. Escalation Boundary: BFS Block Checker vs. TLA+ / Alloy

| Target Problem | Recommended Tool | Why |
|---|---|---|
| Pure business workflow, ledger conservation, finite FSM | `verify_property_ledger.py` / project explicit BFS | Zero dependencies, binds directly to real implementation functions |
| Multi-actor races, consensus, distributed retries, clock skew | **TLA+ / TLC** | Models arbitrary interleavings, network partitions, weak/strong fairness |
| RBAC graph policies, complex object relations & cardinality | **Alloy** | SAT-backed relational counterexample finding across bounded universes |
| Unbounded numeric algorithms / cryptography / parsers | Property-Based Testing (Hypothesis, `fast-check`) + Lean/Coq | Shrinking randomized fuzzing or deductive theorem proving |

## 4. Verification Ledger Schema (`verify/ledger.tsv`)

Tracked in git alongside application code so verification provenance travels with branches:

| Column | Requirement |
|---|---|
| `id` | Unique slug, e.g., `order-conservation` |
| `kind` | One of `state`, `transition`, `precondition`, `postcondition`, `invariant`, `liveness`, `system_seam`, `waived` |
| `property` | Plain, falsifiable single-sentence invariant |
| `covers` | Comma-separated repo-relative file paths under coverage |
| `covers_hash` | 16-char lowercase SHA-256 prefix over sorted normalized `covers` contents |
| `command` | Exact reproducible verification command |
| `level` | `exhaustive`, `bounded`, `sampled`, or `waived` |
| `red` | Path to planted-bug failure log (must contain `FAIL`), or `-` if `waived` |
| `status` | `holds`, `stale`, `broken`, `unproven`, `unchecked`, or `waived` |
| `checked_at` | ISO-8601 UTC timestamp |
| `commit` | Short git SHA of checked state |
| `ran_hash` | SHA-256[:16] at last run (must equal `covers_hash` when `holds`) |

### Ledger State Machine Rules

- **`unproven`**: Check ran green, but `red` file is missing or contains zero `FAIL` evidence -> **BLOCK**.
- **`stale`**: `live_sha256(covers) != covers_hash` or `covers_hash != ran_hash` -> **BLOCK**.
- **`broken` / `unchecked`**: Verification failed or never ran -> **BLOCK**.
- **`holds`**: `live_sha256(covers) == covers_hash == ran_hash` AND `red` proof verified -> **PASS**.
- **`waived`**: Non-logic artifact (styling, static prose) with explicit non-empty `property` rationale -> **PASS**.
