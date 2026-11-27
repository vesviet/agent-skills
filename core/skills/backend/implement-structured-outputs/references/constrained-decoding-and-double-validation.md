# Constrained Decoding & Double-Validation Specifications

Normative reference for `implement-structured-outputs`: grammar/JSON-Schema token masking, dual-layer runtime validation, format-tax mitigation, and bounded repair loops.

## 1. Constrained Decoding Matrix

| Deployment Stack | Grammar / Schema Mechanism | Guarantee Scope |
| :--- | :--- | :--- |
| OpenAI / Gemini API | `response_format: { type: "json_schema", strict: true }` / `responseSchema` | Syntax + declared field types + closed `additionalProperties: false` |
| Self-Hosted vLLM / SGLang | `--guided-decoding-backend xgrammar` / `outlines` | Finite-state / pushdown CFG logit masking at decode step |
| Application Runtime | Pydantic v2 `TypeAdapter.validate_json()` / Zod `safeParse()` | Cross-field invariants, business ranges, regex/domain enums |

## 2. Double-Validation & Bounded Repair Protocol

1. Emit `thought_process` / `reasoning` field **first** in schema to neutralize reasoning-quality drop ("format tax"), then strip it before returning to callers.
2. Check provider safety/refusal fields **before** running JSON parsing.
3. Validate raw decoded JSON via Pydantic/Zod; on `ValidationError`, inject the exact validation error JSON into at most **2** repair attempts.
4. On retry exhaustion (`attempts > 2`), fail closed with a typed `StructuredOutputError` — NEVER fall back to regex or heuristic string slicing.
