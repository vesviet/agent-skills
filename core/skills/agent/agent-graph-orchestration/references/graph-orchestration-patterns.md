# Agent Graph Orchestration — 2026 Durability & Swarm Patterns

Extended reference for [`../SKILL.md`](../SKILL.md).

## Multi-Phase Engineering Graph Sequence

1. Intake / triage
2. Analysis or design (BA, architect, or lead) -> `coordination-plan.json`
3. Implementation (dev roles via `a2a-task.json`)
4. Validation (QA, quality gate -> `validation-result.json`)
5. Review (reviewer, security when needed)
6. Handoff (`implementation-result.json`, docs, deployment plan)

## LangGraph 1.2.x Durable Execution

- **Checkpoint Persistence**: persist state after every node via `SqliteSaver` (local) or `RedisSaver` (distributed prod).
- **Interrupt & Resume**: pause execution via `interrupt()` for HITL/tool approvals and resume safely with `Command(resume=...)`.

## OASF Formalization & Parallel Branch Reducers

- Align graph state, node messages (`a2a-task` / `a2a-artifact`), and metadata registries to Open Agent Schema Framework (OASF) validators at transition boundaries.
- Use `Send` API for dynamic parallel fan-out, typed state reducers to prevent concurrent overwrites, and strict join gates before downstream phase merge.
- For Antigravity `/teamwork`, pair `coordination-plan.json` / `compact-context.py --merge` with `#seq` board progress and sequential `explorer` -> `worker` -> `reviewer` -> `auditor` passes.
