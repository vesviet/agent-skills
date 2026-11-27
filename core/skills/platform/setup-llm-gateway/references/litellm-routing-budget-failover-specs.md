# LiteLLM Routing, Token Budgeting & Circuit Breaker Specifications

Normative reference for `setup-llm-gateway`: centralized egress choke point, multi-provider failover, cost-attribution tuple tracking, and agentic circuit breakers.

## 1. SLO & Cost Attribution Invariants

| Tier | TTFT P95 Budget | TBT P95 Budget | Required Metadata Tuple |
| :--- | :---: | :---: | :--- |
| Interactive | $< 800\text{ ms}$ | $< 25\text{ ms}$ | `x-team-id`, `x-project-id`, `x-user-id`, `x-prompt-version` |
| Batch / Async | $< 3,000\text{ ms}$ | Best-effort | `x-team-id`, `x-project-id`, `x-prompt-version` |

## 2. Failover & Circuit Breaker Rules

- Trigger automatic fallback across virtual model groups on HTTP `429`, `500`, `502`, `503`, `504`, or read timeout (`num_retries: 2`, `cooldown_time: 60s`).
- Enforce **Agentic Session Circuit Breaker**: cap per-session cumulative tokens at $\le 10\%$ of daily team budget; fail closed with HTTP `429` (`budget_exhausted`) on loop runaway.
- Emit OTel GenAI semantic attributes (`gen_ai.system`, `gen_ai.request.model`, `gen_ai.usage.input_tokens`, `gen_ai.usage.output_tokens`); inject keys solely from secret manager env refs (`os.environ/...`), never plaintext.
