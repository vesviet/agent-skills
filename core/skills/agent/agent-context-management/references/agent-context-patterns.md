# Agent Context Management - Extended Patterns & Procedures

> Companion reference for `core/skills/agent/agent-context-management/SKILL.md`

## Extended Context Engineering (2026)

In 2026, agent context management extends beyond tracking user intent and evidence. Context Engineering is the discipline of assembling the right information into the model's context window at the right time while preventing attention degradation ("lost in the middle").

When managing context for a task, enforce:

- **Attention Budgeting & Smart Zones**: place invariant rules and current phase exit criteria in the top 10% (system instructions) and bottom 15% (recency prompt suffix); restrict middle zones to ephemeral working scratchpads
- **PromptOps Lifecycle**: enforce strict Write-Select-Compress-Isolate flow across all multi-turn interactions
- **Context Caching**: leverage Anthropic Prompt Caching and Gemini `cachedContent` for static tool lists and baseline architecture definitions to reduce TTFT and token costs
- **Staleness & Conflict Resolution**: verify timestamps of retrieved data; when external tools report state differing from memory, flag the contradiction and let verified live state supersede stale memory
- **Provenance & Zero Poisoning**: record origin of every injected context fragment; sanitize raw external data before feeding it into the primary reasoning buffer

### 2026: Context Window Optimization

- **Position-aware context assembly:** Avoid "lost-in-the-middle" degradation in large-context models. Place the most critical instructions at the beginning AND end of the context window. Use LLMLingua-2 compression for middle-of-context content that must be preserved but can be compressed.
- **Anthropic/Gemini context caching:** For repeated large system prompts (tools list, documents), use Anthropic's prompt caching or Gemini's `cachedContent` API to reduce TTFT and token costs by 60 to 90 percent.

## Extended Suggested Process

### 1. Restate The Active Goal Internally

Identify:

- the current user request
- any newer correction
- the expected output
- whether the work is a bug, feature, review, or documentation task
- what behavior must stay stable

### 2. Gather Required Constraints

Check the applicable source of truth:

- repo rules
- active role or workflow
- relevant skill instructions
- open validation requirements
- current phase exit criteria if already established

### 3. Track Evidence

Keep a compact record of:

- current phase and active owner
- phase entry condition and exit condition
- files inspected
- decisions already made
- commands or validators run
- failures and fixes attempted
- reproduction status or feature acceptance criteria when relevant
- likely impact radius and dependent areas
- unresolved assumptions

### 4. Preserve Continuity

After a long run, interruption, or context transition:

- continue from the last confirmed state
- re-check only the facts needed for the next action
- avoid duplicating completed exploration
- reopen the prior phase if new evidence invalidates an earlier conclusion
- verify the final answer matches the newest request

### 5. Report Clearly

When reporting progress or completion, include only high-signal context:

- current phase and active owner
- what changed
- what passed
- what remains risky
- what was skipped
- what must happen before the next phase begins

## Output Format Reference

Use this format when a task needs an internal or user-visible state checkpoint:

```markdown
## Working State

Work type:
- ...

Current goal:
- ...

Phase control:
- Current phase:
- Active owner:
- Exit criteria:

Preserved behavior:
- ...

Evidence:
- ...

Impact radius:
- ...

Open questions or blockers:
- ...

Next safe action:
- ...
```

## Related

- `core/skills/agent/agent-tool-orchestration/SKILL.md` — Choose and sequence tools without losing context
- `core/skills/agent/agent-prompt-lifecycle/SKILL.md` — Track prompt evaluation evidence and version history
- `core/skills/agent/agent-quality-gate/SKILL.md` — Run the right validators before completion
- `core/skills/agent/agent-handoff/SKILL.md` — Produce a concise continuation or completion summary
- `core/skills/backend/navigate-service/SKILL.md` — Gather codebase context for service work
- `core/skills/meetings-analysis/meeting-review/SKILL.md` — Structure multi-perspective decisions