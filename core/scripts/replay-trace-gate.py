#!/usr/bin/env python3
"""CI trace-replay regression gate for OTel GenAI agent trace JSONL logs.

Validates span files against agent-trace-span.json, causal/timestamp ordering
invariants, tool-call/token/USD budgets, and optional baseline/rules contracts.
"""

from __future__ import annotations

import argparse
import importlib.util
import json
import math
import os
import sys
import tempfile
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

try:
    from jsonschema import Draft202012Validator
except ImportError:  # pragma: no cover
    Draft202012Validator = None  # type: ignore[assignment]

try:
    import yaml
except ImportError:  # pragma: no cover
    yaml = None  # type: ignore[assignment]

if sys.platform == "win32":
    for _stream in (sys.stdout, sys.stderr):
        if hasattr(_stream, "reconfigure"):
            try:
                _stream.reconfigure(encoding="utf-8", errors="replace")
            except Exception:
                pass


LIFECYCLE_OPS = {
    "sessionstart",
    "sessionend",
    "stop",
    "invoke_agent",
    "invoke_workflow",
    "plan",
}

VALID_STATUSES = {"ok", "error", "unset"}
VALID_SPAN_KINDS = {"INTERNAL", "SERVER", "CLIENT", "PRODUCER", "CONSUMER"}

MODEL_PRICING: dict[str, dict[str, float]] = {
    "claude-3-7-sonnet": {"input": 3.0, "output": 15.0, "cache_read": 0.30, "reasoning": 15.0},
    "claude-3-5-sonnet": {"input": 3.0, "output": 15.0, "cache_read": 0.30, "reasoning": 15.0},
    "claude-3-5-haiku": {"input": 0.80, "output": 4.0, "cache_read": 0.08, "reasoning": 4.0},
    "gpt-4o": {"input": 2.50, "output": 10.0, "cache_read": 1.25, "reasoning": 10.0},
    "gpt-4o-mini": {"input": 0.15, "output": 0.60, "cache_read": 0.075, "reasoning": 0.60},
    "deepseek-r1": {"input": 0.55, "output": 2.19, "cache_read": 0.14, "reasoning": 2.19},
    "deepseek-v3": {"input": 0.27, "output": 1.10, "cache_read": 0.07, "reasoning": 1.10},
    "gemini-2.0-flash": {"input": 0.10, "output": 0.40, "cache_read": 0.025, "reasoning": 0.40},
}


def pack_root() -> Path:
    env = os.environ.get("AGENT_SKILLS_ROOT", "").strip()
    if env:
        return Path(env)
    return Path(__file__).resolve().parents[2]


def _load_task_contract_mod() -> Any:
    tc_path = Path(__file__).resolve().parent / "task-contract.py"
    if not tc_path.is_file():
        tc_path = pack_root() / "core" / "scripts" / "task-contract.py"
    spec = importlib.util.spec_from_file_location("task_contract_mod", str(tc_path))
    if spec is None or spec.loader is None:
        raise RuntimeError(f"Cannot load task-contract helper from {tc_path}")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def parse_iso_ts(raw: Any) -> float | None:
    if not isinstance(raw, str) or not raw.strip():
        return None
    text = raw.strip()
    if "T" not in text and " " not in text:
        return None
    try:
        dt = datetime.fromisoformat(text.replace("Z", "+00:00"))
        if dt.tzinfo is None:
            dt = dt.replace(tzinfo=timezone.utc)
        return dt.timestamp()
    except ValueError:
        return None


def _is_non_neg_int(val: Any) -> bool:
    return isinstance(val, int) and not isinstance(val, bool) and val >= 0


def _is_non_neg_num(val: Any) -> bool:
    return isinstance(val, (int, float)) and not isinstance(val, bool) and val >= 0


def _safe_int(val: Any, default: int = 0) -> int:
    if isinstance(val, bool):
        return default
    try:
        if val is None or val == "":
            return default
        return int(val)
    except (TypeError, ValueError):
        return default


def calculate_cost_usd(
    model: str,
    input_tokens: int = 0,
    output_tokens: int = 0,
    cache_read_tokens: int = 0,
    reasoning_tokens: int = 0,
) -> float:
    pricing = MODEL_PRICING.get((model or "").lower()) or MODEL_PRICING["claude-3-5-haiku"]
    input_cost = (input_tokens / 1_000_000) * pricing["input"]
    output_cost = (output_tokens / 1_000_000) * pricing["output"]
    cache_cost = (cache_read_tokens / 1_000_000) * pricing.get("cache_read", 0.0)
    reasoning_cost = (reasoning_tokens / 1_000_000) * pricing.get("reasoning", pricing["output"])
    return round(input_cost + output_cost + cache_cost + reasoning_cost, 6)


def _validate_span_schema(
    span: dict[str, Any],
    line_no: int,
    validator: Any | None,
) -> list[dict[str, Any]]:
    violations: list[dict[str, Any]] = []

    for req in ("trace_id", "span_id", "role", "operation", "status"):
        val = span.get(req)
        if not isinstance(val, str) or not val.strip():
            violations.append({
                "type": "schema_violation",
                "line": line_no,
                "field": req,
                "message": f"Line {line_no}: missing or empty required field '{req}'",
            })

    status = span.get("status")
    if isinstance(status, str) and status not in VALID_STATUSES:
        violations.append({
            "type": "schema_violation",
            "line": line_no,
            "field": "status",
            "message": f"Line {line_no}: invalid status {status!r} (expected one of {sorted(VALID_STATUSES)})",
        })

    span_kind = span.get("span_kind")
    if span_kind is not None and (not isinstance(span_kind, str) or span_kind not in VALID_SPAN_KINDS):
        violations.append({
            "type": "schema_violation",
            "line": line_no,
            "field": "span_kind",
            "message": f"Line {line_no}: invalid span_kind {span_kind!r}",
        })

    for ts_field in ("start_time", "end_time"):
        if ts_field in span and span[ts_field] is not None:
            if parse_iso_ts(span[ts_field]) is None:
                violations.append({
                    "type": "schema_violation",
                    "line": line_no,
                    "field": ts_field,
                    "message": f"Line {line_no}: invalid ISO-8601 {ts_field}={span[ts_field]!r}",
                })

    attrs = span.get("attributes")
    if attrs is not None and not isinstance(attrs, dict):
        violations.append({
            "type": "schema_violation",
            "line": line_no,
            "field": "attributes",
            "message": f"Line {line_no}: attributes must be an object",
        })
    elif isinstance(attrs, dict):
        for tok_field in (
            "input_tokens",
            "output_tokens",
            "reasoning_tokens",
            "cache_read_tokens",
            "cache_creation_tokens",
            "total_tokens",
            "gen_ai.usage.input_tokens",
            "gen_ai.usage.output_tokens",
            "gen_ai.usage.total_tokens",
        ):
            if tok_field in attrs and attrs[tok_field] is not None:
                if not _is_non_neg_int(attrs[tok_field]):
                    violations.append({
                        "type": "schema_violation",
                        "line": line_no,
                        "field": f"attributes.{tok_field}",
                        "message": f"Line {line_no}: attributes.{tok_field} must be a non-negative integer",
                    })
        for cost_field in ("cost_usd", "gen_ai.usage.cost_usd"):
            if cost_field in attrs and attrs[cost_field] is not None:
                if not _is_non_neg_num(attrs[cost_field]):
                    violations.append({
                        "type": "schema_violation",
                        "line": line_no,
                        "field": f"attributes.{cost_field}",
                        "message": f"Line {line_no}: attributes.{cost_field} must be a non-negative number",
                    })

    if "cost_usd" in span and span["cost_usd"] is not None and not _is_non_neg_num(span["cost_usd"]):
        violations.append({
            "type": "schema_violation",
            "line": line_no,
            "field": "cost_usd",
            "message": f"Line {line_no}: cost_usd must be a non-negative number",
        })

    if validator is not None:
        seen_msgs = {v["message"] for v in violations}
        for err in validator.iter_errors(span):
            msg = f"Line {line_no}: schema: {err.message}"
            if msg not in seen_msgs:
                violations.append({
                    "type": "schema_violation",
                    "line": line_no,
                    "message": msg,
                })
                seen_msgs.add(msg)

    return violations


def _span_step_label(span: dict[str, Any]) -> str:
    attrs = span.get("attributes") if isinstance(span.get("attributes"), dict) else {}
    tool = str(attrs.get("tool_name") or "").strip()
    op = str(span.get("operation") or "").strip()
    return tool or op


def _compute_metrics(spans: list[dict[str, Any]]) -> dict[str, Any]:
    tool_calls = 0
    total_tokens = 0
    reasoning_tokens = 0
    total_cost_usd = 0.0
    error_spans = 0

    for span in spans:
        attrs = span.get("attributes") if isinstance(span.get("attributes"), dict) else {}
        hook = str(attrs.get("hook") or "").strip().lower()
        op = str(span.get("operation") or "").strip().lower()
        status = str(span.get("status") or "").strip().lower()
        if status == "error":
            error_spans += 1

        inp = _safe_int(attrs.get("input_tokens") if "input_tokens" in attrs else attrs.get("gen_ai.usage.input_tokens"))
        out = _safe_int(attrs.get("output_tokens") if "output_tokens" in attrs else attrs.get("gen_ai.usage.output_tokens"))
        reason_tok = _safe_int(
            attrs.get("reasoning_tokens")
            if "reasoning_tokens" in attrs
            else attrs.get("gen_ai.usage.reasoning.output_tokens")
        )
        cache_read = _safe_int(
            attrs.get("cache_read_tokens")
            if "cache_read_tokens" in attrs
            else attrs.get("gen_ai.usage.cache_read.input_tokens")
        )
        explicit_total = _safe_int(
            attrs.get("total_tokens") if "total_tokens" in attrs else attrs.get("gen_ai.usage.total_tokens")
        )
        total_tokens += explicit_total if explicit_total > 0 else (inp + out)
        reasoning_tokens += reason_tok

        raw_cost = attrs.get("cost_usd")
        if raw_cost is None:
            raw_cost = attrs.get("gen_ai.usage.cost_usd")
        if raw_cost is None:
            raw_cost = span.get("cost_usd")
        if raw_cost is not None and not isinstance(raw_cost, bool):
            try:
                total_cost_usd += float(raw_cost)
            except (TypeError, ValueError):
                pass
        elif inp or out or reason_tok or cache_read:
            model = str(attrs.get("model") or attrs.get("gen_ai.request.model") or "")
            total_cost_usd += calculate_cost_usd(model, inp, out, cache_read, reason_tok)

        is_lifecycle = hook in {"sessionstart", "sessionend", "stop"} or op in LIFECYCLE_OPS
        if not is_lifecycle:
            tool_calls += 1

    return {
        "span_count": len(spans),
        "tool_calls": tool_calls,
        "total_tokens": total_tokens,
        "reasoning_tokens": reasoning_tokens,
        "total_cost_usd": round(total_cost_usd, 6),
        "error_spans": error_spans,
    }


def _check_ordering_single_trace(
    records: list[tuple[int, dict[str, Any]]],
    *,
    strict_tree: bool = False,
) -> list[dict[str, Any]]:
    violations: list[dict[str, Any]] = []
    by_id: dict[str, tuple[int, dict[str, Any]]] = {}
    parent_of: dict[str, str] = {}

    for line_no, span in records:
        sid = span.get("span_id")
        if isinstance(sid, str) and sid:
            by_id[sid] = (line_no, span)
            pid = span.get("parent_span_id")
            if isinstance(pid, str) and pid:
                parent_of[sid] = pid

    # Check cycles in parent_span_id links.
    for sid in parent_of:
        seen: set[str] = {sid}
        cur = parent_of.get(sid)
        while cur:
            if cur in seen:
                violations.append({
                    "type": "ordering_violation",
                    "span_id": sid,
                    "message": f"Cycle detected in parent_span_id chain involving span '{sid}'",
                })
                break
            seen.add(cur)
            cur = parent_of.get(cur)

    # Check per-span start <= end and parent-child interval containment.
    for line_no, span in records:
        sid = str(span.get("span_id") or "")
        st = parse_iso_ts(span.get("start_time"))
        et = parse_iso_ts(span.get("end_time"))
        if st is not None and et is not None and st > et + 1e-6:
            violations.append({
                "type": "ordering_violation",
                "line": line_no,
                "span_id": sid,
                "message": f"Line {line_no}: span '{sid}' start_time exceeds end_time",
            })

        pid = span.get("parent_span_id")
        if isinstance(pid, str) and pid:
            if pid not in by_id:
                if strict_tree:
                    violations.append({
                        "type": "ordering_violation",
                        "line": line_no,
                        "span_id": sid,
                        "message": f"Line {line_no}: dangling parent_span_id '{pid}'",
                    })
            else:
                p_line, p_span = by_id[pid]
                pst = parse_iso_ts(p_span.get("start_time"))
                pet = parse_iso_ts(p_span.get("end_time"))
                if st is not None and pst is not None and st < pst - 1e-6:
                    violations.append({
                        "type": "ordering_violation",
                        "line": line_no,
                        "span_id": sid,
                        "message": (
                            f"Line {line_no}: child span '{sid}' start_time precedes "
                            f"parent '{pid}' (line {p_line})"
                        ),
                    })
                if et is not None and pet is not None and et > pet + 1e-6:
                    violations.append({
                        "type": "ordering_violation",
                        "line": line_no,
                        "span_id": sid,
                        "message": (
                            f"Line {line_no}: child span '{sid}' end_time exceeds "
                            f"parent '{pid}' (line {p_line})"
                        ),
                    })

    # Check sibling monotonicity within each parent group (concurrent branches under
    # distinct parents are permitted to interleave in wall-clock time).
    last_by_parent: dict[str | None, tuple[int, str, float]] = {}

    for line_no, span in records:
        sid = str(span.get("span_id") or "")
        st = parse_iso_ts(span.get("start_time"))
        if st is None:
            continue
        raw_pid = span.get("parent_span_id")
        pid = raw_pid if isinstance(raw_pid, str) and raw_pid else None

        if pid in last_by_parent:
            p_line, p_sid, p_st = last_by_parent[pid]
            if st < p_st - 1e-6:
                violations.append({
                    "type": "ordering_violation",
                    "line": line_no,
                    "span_id": sid,
                    "message": (
                        f"Line {line_no}: sibling span '{sid}' start_time precedes "
                        f"previous sibling '{p_sid}' (line {p_line})"
                    ),
                })
        last_by_parent[pid] = (line_no, sid, st)

    return violations


def _check_ordering(
    records: list[tuple[int, dict[str, Any]]],
    *,
    strict_tree: bool = False,
    allow_multi_trace: bool = False,
) -> list[dict[str, Any]]:
    if not allow_multi_trace:
        return _check_ordering_single_trace(records, strict_tree=strict_tree)
    grouped: dict[str, list[tuple[int, dict[str, Any]]]] = {}
    for line_no, span in records:
        tid = str(span.get("trace_id") or "")
        grouped.setdefault(tid, []).append((line_no, span))
    violations: list[dict[str, Any]] = []
    for group in grouped.values():
        violations.extend(_check_ordering_single_trace(group, strict_tree=strict_tree))
    return violations


def _ordered_spans(records: list[tuple[int, dict[str, Any]]]) -> list[dict[str, Any]]:
    indexed: list[tuple[float, int, dict[str, Any]]] = []
    last_seen_ts = 0.0
    for line_no, span in records:
        st = parse_iso_ts(span.get("start_time") or span.get("end_time") or span.get("timestamp"))
        if st is not None:
            last_seen_ts = st
            sort_ts = st
        else:
            sort_ts = last_seen_ts
        indexed.append((sort_ts, line_no, span))
    indexed.sort(key=lambda item: (item[0], item[1]))
    return [item[2] for item in indexed]


def _check_rules_and_baseline(
    records: list[tuple[int, dict[str, Any]]],
    metrics: dict[str, Any],
    *,
    rules: dict[str, Any] | None,
    baseline_spans: list[dict[str, Any]] | None,
    disallow_error_spans: bool,
) -> list[dict[str, Any]]:
    violations: list[dict[str, Any]] = []
    ordered = _ordered_spans(records)
    labels = [_span_step_label(s) for s in ordered]
    roles_seen = {str(s.get("role") or "") for s in ordered}

    if disallow_error_spans and metrics["error_spans"] > 0:
        violations.append({
            "type": "error_span_regression",
            "count": metrics["error_spans"],
            "message": f"Trace contains {metrics['error_spans']} error span(s) while error spans are disallowed",
        })

    if rules:
        if rules.get("allow_error_spans") is False and metrics["error_spans"] > 0:
            violations.append({
                "type": "error_span_regression",
                "count": metrics["error_spans"],
                "message": f"Rules disallow error spans ({metrics['error_spans']} found)",
            })

        req_roles = rules.get("required_roles") or []
        for role in req_roles:
            if role not in roles_seen:
                violations.append({
                    "type": "missing_required_role",
                    "role": role,
                    "message": f"Required role '{role}' missing from trace",
                })

        req_order = rules.get("required_order") or []
        if req_order:
            pos = 0
            for label in labels:
                if pos < len(req_order) and label == req_order[pos]:
                    pos += 1
            if pos < len(req_order):
                violations.append({
                    "type": "order_regression",
                    "expected_order": req_order,
                    "observed_labels": labels,
                    "message": f"Required step order {req_order} violated; missing from '{req_order[pos]}'",
                })

        for rule in rules.get("forbidden_transitions") or []:
            if isinstance(rule, (list, tuple)) and len(rule) == 2:
                src, dst = str(rule[0]), str(rule[1])
            elif isinstance(rule, dict):
                src, dst = str(rule.get("from", "")), str(rule.get("to", ""))
            else:
                continue
            for i in range(len(labels) - 1):
                if labels[i] == src and labels[i + 1] == dst:
                    violations.append({
                        "type": "forbidden_transition",
                        "from": src,
                        "to": dst,
                        "message": f"Forbidden transition observed: '{src}' -> '{dst}'",
                    })

    if baseline_spans is not None:
        base_ordered = _ordered_spans([(i + 1, s) for i, s in enumerate(baseline_spans)])
        base_seq = [(str(s.get("role") or ""), str(s.get("operation") or ""), _span_step_label(s)) for s in base_ordered]
        cur_seq = [(str(s.get("role") or ""), str(s.get("operation") or ""), _span_step_label(s)) for s in ordered]
        pos = 0
        for item in cur_seq:
            if pos < len(base_seq) and item == base_seq[pos]:
                pos += 1
        if pos < len(base_seq):
            violations.append({
                "type": "baseline_sequence_regression",
                "expected_step": list(base_seq[pos]),
                "message": f"Baseline sequence mismatch starting at step {base_seq[pos]}",
            })

        base_errors = sum(1 for s in baseline_spans if str(s.get("status") or "").lower() == "error")
        if metrics["error_spans"] > base_errors:
            violations.append({
                "type": "baseline_error_regression",
                "baseline_errors": base_errors,
                "observed_errors": metrics["error_spans"],
                "message": f"Error spans increased from baseline {base_errors} to {metrics['error_spans']}",
            })

    return violations


def validate_trace_file(
    trace_path: Path,
    *,
    validator: Any | None = None,
    rules: dict[str, Any] | None = None,
    baseline_spans: list[dict[str, Any]] | None = None,
    budgets: dict[str, Any] | None = None,
    disallow_error_spans: bool = False,
    strict_tree: bool = False,
    allow_multi_trace: bool = False,
) -> dict[str, Any]:
    raw_lines = trace_path.read_text(encoding="utf-8", errors="replace").splitlines()
    records: list[tuple[int, dict[str, Any]]] = []
    violations: list[dict[str, Any]] = []

    for line_no, raw in enumerate(raw_lines, start=1):
        stripped = raw.strip()
        if not stripped:
            continue
        try:
            obj = json.loads(stripped)
        except json.JSONDecodeError as exc:
            violations.append({
                "type": "corrupt_json",
                "line": line_no,
                "message": f"Line {line_no}: corrupt JSON ({exc})",
            })
            continue
        if not isinstance(obj, dict):
            violations.append({
                "type": "corrupt_json",
                "line": line_no,
                "message": f"Line {line_no}: span entry must be a JSON object",
            })
            continue
        records.append((line_no, obj))

    if not records and not violations:
        violations.append({
            "type": "empty_trace",
            "message": f"Trace file contains zero spans: {trace_path}",
        })

    trace_ids: set[str] = set()
    span_keys: set[tuple[str, str]] = set()
    for line_no, span in records:
        violations.extend(_validate_span_schema(span, line_no, validator))
        tid = span.get("trace_id")
        tid_key = tid.strip() if isinstance(tid, str) and tid.strip() else ""
        if tid_key:
            trace_ids.add(tid_key)
        sid = span.get("span_id")
        if isinstance(sid, str) and sid.strip():
            skey = (tid_key, sid) if allow_multi_trace else ("", sid)
            if skey in span_keys:
                violations.append({
                    "type": "duplicate_span_id",
                    "line": line_no,
                    "span_id": sid,
                    "message": f"Line {line_no}: duplicate span_id '{sid}'",
                })
            span_keys.add(skey)

    if not allow_multi_trace and len(trace_ids) > 1:
        violations.append({
            "type": "inconsistent_trace_id",
            "trace_ids": sorted(trace_ids),
            "message": f"Multiple trace_id values in single trace file: {sorted(trace_ids)}",
        })

    if records:
        violations.extend(_check_ordering(records, strict_tree=strict_tree, allow_multi_trace=allow_multi_trace))

    spans_only = [s for _, s in records]
    metrics = _compute_metrics(spans_only)

    if records:
        violations.extend(
            _check_rules_and_baseline(
                records,
                metrics,
                rules=rules,
                baseline_spans=baseline_spans,
                disallow_error_spans=disallow_error_spans,
            )
        )

    eff_budgets = budgets or {}
    max_calls = eff_budgets.get("max_tool_calls")
    if max_calls is not None and metrics["tool_calls"] > max_calls:
        violations.append({
            "type": "budget_exceeded",
            "metric": "tool_calls",
            "observed": metrics["tool_calls"],
            "limit": max_calls,
            "message": f"Tool calls {metrics['tool_calls']} exceeds budget {max_calls}",
        })

    max_tokens = eff_budgets.get("max_tokens")
    if max_tokens is not None and metrics["total_tokens"] > max_tokens:
        violations.append({
            "type": "budget_exceeded",
            "metric": "total_tokens",
            "observed": metrics["total_tokens"],
            "limit": max_tokens,
            "message": f"Total tokens {metrics['total_tokens']} exceeds budget {max_tokens}",
        })

    max_cost = eff_budgets.get("max_cost_usd")
    if max_cost is not None and metrics["total_cost_usd"] > max_cost + 1e-9:
        violations.append({
            "type": "budget_exceeded",
            "metric": "total_cost_usd",
            "observed": metrics["total_cost_usd"],
            "limit": max_cost,
            "message": f"Total cost ${metrics['total_cost_usd']:.6f} exceeds budget ${max_cost:.6f}",
        })

    passed = len(violations) == 0
    return {
        "file": str(trace_path),
        "trace_ids": sorted(trace_ids),
        "passed": passed,
        "span_count": metrics["span_count"],
        "tool_calls": metrics["tool_calls"],
        "total_tokens": metrics["total_tokens"],
        "reasoning_tokens": metrics["reasoning_tokens"],
        "total_cost_usd": metrics["total_cost_usd"],
        "error_spans": metrics["error_spans"],
        "violations": violations,
    }


def _validate_rules_dict(rules: dict[str, Any]) -> None:
    if "allow_error_spans" in rules and rules["allow_error_spans"] is not None:
        if not isinstance(rules["allow_error_spans"], bool):
            raise ValueError("Rules field 'allow_error_spans' must be a boolean")
    for list_key in ("required_roles", "required_order"):
        if list_key in rules and rules[list_key] is not None:
            val = rules[list_key]
            if not isinstance(val, list) or not all(isinstance(x, str) for x in val):
                raise ValueError(f"Rules field '{list_key}' must be a list of strings")
    if "forbidden_transitions" in rules and rules["forbidden_transitions"] is not None:
        ft = rules["forbidden_transitions"]
        if not isinstance(ft, list):
            raise ValueError("Rules field 'forbidden_transitions' must be a list")
        for idx, item in enumerate(ft):
            if isinstance(item, (list, tuple)):
                if len(item) != 2 or not all(isinstance(x, str) for x in item):
                    raise ValueError(f"forbidden_transitions[{idx}] must be a 2-string pair")
            elif isinstance(item, dict):
                if not isinstance(item.get("from"), str) or not isinstance(item.get("to"), str):
                    raise ValueError(f"forbidden_transitions[{idx}] object must have string 'from' and 'to'")
            else:
                raise ValueError(f"forbidden_transitions[{idx}] must be a 2-element list or {{from, to}} object")
    for int_key in ("max_tool_calls", "max_tokens"):
        if int_key in rules and rules[int_key] is not None:
            if not _is_non_neg_int(rules[int_key]):
                raise ValueError(f"Rules field '{int_key}' must be a non-negative integer")
    if "max_cost_usd" in rules and rules["max_cost_usd"] is not None:
        val = rules["max_cost_usd"]
        if not _is_non_neg_num(val) or not math.isfinite(float(val)):
            raise ValueError("Rules field 'max_cost_usd' must be a non-negative finite number")


def _load_rules_file(path: Path) -> dict[str, Any]:
    text = path.read_text(encoding="utf-8")
    if path.suffix.lower() in {".yaml", ".yml"}:
        if yaml is None:
            raise RuntimeError("PyYAML is required to parse YAML rules files")
        data = yaml.safe_load(text)
    else:
        data = json.loads(text)
    if not isinstance(data, dict):
        raise ValueError("Rules file must decode to a JSON/YAML object")
    _validate_rules_dict(data)
    return data


def _load_baseline_spans(path: Path) -> list[dict[str, Any]]:
    spans: list[dict[str, Any]] = []
    for line_no, raw in enumerate(path.read_text(encoding="utf-8").splitlines(), start=1):
        stripped = raw.strip()
        if not stripped:
            continue
        obj = json.loads(stripped)
        if not isinstance(obj, dict):
            raise ValueError(f"Baseline line {line_no} is not a JSON object")
        spans.append(obj)
    if not spans:
        raise ValueError(f"Baseline trace is empty: {path}")
    return spans


def evaluate_traces(
    *,
    trace_files: list[Path],
    traces_dir: Path | None,
    schema_path: Path,
    baseline_path: Path | None = None,
    rules_path: Path | None = None,
    contract_path: Path | None = None,
    max_tool_calls: int | None = None,
    max_tokens: int | None = None,
    max_cost_usd: float | None = None,
    disallow_error_spans: bool = False,
    strict_tree: bool = False,
    allow_multi_trace: bool = False,
) -> tuple[int, dict[str, Any]]:
    if not schema_path.is_file():
        return 2, {"passed": False, "error": f"Schema file not found: {schema_path}", "violations": [], "results": []}
    try:
        schema_obj = json.loads(schema_path.read_text(encoding="utf-8"))
        validator = Draft202012Validator(schema_obj) if Draft202012Validator is not None else None
        if validator is not None:
            Draft202012Validator.check_schema(schema_obj)
    except Exception as exc:
        return 2, {"passed": False, "error": f"Invalid schema {schema_path}: {exc}", "violations": [], "results": []}

    rules: dict[str, Any] | None = None
    if rules_path is not None:
        if not rules_path.is_file():
            return 2, {"passed": False, "error": f"Rules file not found: {rules_path}", "violations": [], "results": []}
        try:
            rules = _load_rules_file(rules_path)
        except Exception as exc:
            return 2, {"passed": False, "error": f"Invalid rules file {rules_path}: {exc}", "violations": [], "results": []}

    baseline_spans: list[dict[str, Any]] | None = None
    if baseline_path is not None:
        if not baseline_path.is_file():
            return 2, {"passed": False, "error": f"Baseline trace not found: {baseline_path}", "violations": [], "results": []}
        try:
            baseline_spans = _load_baseline_spans(baseline_path)
        except Exception as exc:
            return 2, {"passed": False, "error": f"Invalid baseline trace {baseline_path}: {exc}", "violations": [], "results": []}

    contract_budgets: dict[str, Any] = {}
    if contract_path is not None:
        try:
            tc_mod = _load_task_contract_mod()
            contract = tc_mod.load_contract(contract_path, validate=True)
            contract_budgets = dict(contract.get("budgets") or {})
        except Exception as exc:
            return 2, {"passed": False, "error": f"Invalid TaskContract {contract_path}: {exc}", "violations": [], "results": []}

    for flag_name, val in (("--max-tool-calls", max_tool_calls), ("--max-tokens", max_tokens), ("--max-cost-usd", max_cost_usd)):
        if val is not None and (isinstance(val, bool) or not math.isfinite(float(val)) or val < 0):
            return 2, {"passed": False, "error": f"{flag_name} must be >= 0", "violations": [], "results": []}

    eff_budgets: dict[str, Any] = {}
    for key in ("max_tool_calls", "max_tokens", "max_cost_usd"):
        if key in contract_budgets and contract_budgets[key] is not None:
            eff_budgets[key] = contract_budgets[key]
        if rules and key in rules and rules[key] is not None:
            eff_budgets[key] = rules[key]
    if max_tool_calls is not None:
        eff_budgets["max_tool_calls"] = max_tool_calls
    if max_tokens is not None:
        eff_budgets["max_tokens"] = max_tokens
    if max_cost_usd is not None:
        eff_budgets["max_cost_usd"] = max_cost_usd

    for int_key in ("max_tool_calls", "max_tokens"):
        if int_key in eff_budgets and not _is_non_neg_int(eff_budgets[int_key]):
            return 2, {"passed": False, "error": f"Budget '{int_key}' must be a non-negative integer", "violations": [], "results": []}
    if "max_cost_usd" in eff_budgets:
        cval = eff_budgets["max_cost_usd"]
        if not _is_non_neg_num(cval) or not math.isfinite(float(cval)):
            return 2, {"passed": False, "error": "Budget 'max_cost_usd' must be a non-negative finite number", "violations": [], "results": []}

    targets: list[Path] = []
    if trace_files:
        for tf in trace_files:
            if not tf.is_file():
                return 2, {"passed": False, "error": f"Trace file not found: {tf}", "violations": [], "results": []}
            targets.append(tf)
    else:
        assert traces_dir is not None
        if not traces_dir.is_dir():
            return 2, {"passed": False, "error": f"Traces directory not found: {traces_dir}", "violations": [], "results": []}
        targets = sorted(traces_dir.glob("*.jsonl"))
        if not targets:
            return 1, {
                "passed": False,
                "traces_checked": 0,
                "failed_traces": 0,
                "violations": [{"type": "no_traces_found", "message": f"No .jsonl trace files found in {traces_dir}"}],
                "results": [],
                "message": f"No .jsonl trace files found in {traces_dir}",
            }

    results: list[dict[str, Any]] = []
    all_violations: list[dict[str, Any]] = []
    for tf in targets:
        res = validate_trace_file(
            tf,
            validator=validator,
            rules=rules,
            baseline_spans=baseline_spans,
            budgets=eff_budgets,
            disallow_error_spans=disallow_error_spans,
            strict_tree=strict_tree,
            allow_multi_trace=allow_multi_trace,
        )
        results.append(res)
        for v in res["violations"]:
            v_copy = dict(v)
            v_copy["file"] = str(tf)
            all_violations.append(v_copy)

    failed_count = sum(1 for r in results if not r["passed"])
    passed = failed_count == 0
    payload: dict[str, Any] = {
        "passed": passed,
        "traces_checked": len(results),
        "failed_traces": failed_count,
        "budgets": eff_budgets,
        "violations": all_violations,
        "results": results,
        "message": (
            f"Trace replay gate passed ({len(results)} trace(s) checked)"
            if passed
            else f"Trace replay gate failed ({failed_count}/{len(results)} trace(s) failed, {len(all_violations)} violation(s))"
        ),
    }
    return (0 if passed else 1), payload


def run_self_test() -> int:
    root = pack_root()
    schema_path = root / "core" / "contracts" / "schemas" / "agent-trace-span.json"
    golden_path = root / "core" / "observability" / "golden-traces" / "feature-delivery-trace.jsonl"
    assert schema_path.is_file(), f"Missing schema: {schema_path}"
    assert golden_path.is_file(), f"Missing golden trace: {golden_path}"

    # 1. Golden trace passes default gate.
    rc_ok, res_ok = evaluate_traces(trace_files=[golden_path], traces_dir=None, schema_path=schema_path)
    assert rc_ok == 0 and res_ok["passed"] is True, res_ok
    assert res_ok["results"][0]["tool_calls"] == 3, res_ok

    # 2. Golden trace fails when max_tool_calls=2.
    rc_budget, _ = evaluate_traces(trace_files=[golden_path], traces_dir=None, schema_path=schema_path, max_tool_calls=2)
    assert rc_budget == 1

    with tempfile.TemporaryDirectory() as tmp:
        tmp_dir = Path(tmp)
        tid = "1" * 32

        # 3. Post-order nested spans pass containment & ordering.
        post_order = tmp_dir / "post-order.jsonl"
        post_order.write_text(
            json.dumps({
                "trace_id": tid,
                "span_id": "c100000000000001",
                "parent_span_id": "p100000000000001",
                "role": "backend-developer",
                "operation": "execute_tool",
                "start_time": "2026-12-03T10:01:00Z",
                "end_time": "2026-12-03T10:02:00Z",
                "status": "ok",
            }) + "\n" + json.dumps({
                "trace_id": tid,
                "span_id": "p100000000000001",
                "role": "agent-coordinator",
                "operation": "invoke_agent",
                "start_time": "2026-12-03T10:00:00Z",
                "end_time": "2026-12-03T10:03:00Z",
                "status": "ok",
            }) + "\n",
            encoding="utf-8",
        )
        rc_post, res_post = evaluate_traces(trace_files=[post_order], traces_dir=None, schema_path=schema_path)
        assert rc_post == 0, res_post

        # 4. Schema invalid status -> fail.
        bad_schema = tmp_dir / "bad-schema.jsonl"
        bad_schema.write_text(
            json.dumps({"trace_id": tid, "span_id": "s1", "role": "reviewer", "operation": "review", "status": "OK"}) + "\n",
            encoding="utf-8",
        )
        rc_bad, _ = evaluate_traces(trace_files=[bad_schema], traces_dir=None, schema_path=schema_path)
        assert rc_bad == 1

        # 5. Out-of-order timestamps -> fail.
        bad_order = tmp_dir / "bad-order.jsonl"
        bad_order.write_text(
            json.dumps({
                "trace_id": tid,
                "span_id": "s1",
                "role": "agent-coordinator",
                "operation": "invoke_workflow",
                "start_time": "2026-12-03T10:10:00Z",
                "end_time": "2026-12-03T10:05:00Z",
                "status": "ok",
            }) + "\n",
            encoding="utf-8",
        )
        rc_ord, _ = evaluate_traces(trace_files=[bad_order], traces_dir=None, schema_path=schema_path)
        assert rc_ord == 1

    print("replay-trace-gate self-test PASSED.")
    return 0


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="CI trace-replay regression gate verifying span schema, causal order, and budgets."
    )
    parser.add_argument("trace_path", nargs="?", type=Path, default=None, help="Optional positional trace JSONL file.")
    parser.add_argument("--trace", action="append", type=Path, default=None, help="Trace JSONL file to validate (repeatable).")
    parser.add_argument("--traces-dir", type=Path, default=None, help="Directory of *.jsonl traces (default: golden-traces).")
    parser.add_argument("--schema", type=Path, default=None, help="Path to agent-trace-span.json schema.")
    parser.add_argument("--baseline", type=Path, default=None, help="Baseline golden trace JSONL for sequence regression check.")
    parser.add_argument("--rules", type=Path, default=None, help="JSON/YAML replay rules file.")
    parser.add_argument("--contract", type=Path, default=None, help="TaskContract JSON supplying default budgets.")
    parser.add_argument("--max-tool-calls", type=int, default=None, help="Maximum permitted non-lifecycle tool calls.")
    parser.add_argument("--max-tokens", type=int, default=None, help="Maximum permitted total tokens.")
    parser.add_argument("--max-cost-usd", type=float, default=None, help="Maximum permitted cost in USD.")
    parser.add_argument("--allow-error-spans", action="store_true", help="Allow error-status spans (default).")
    parser.add_argument("--disallow-error-spans", action="store_true", help="Fail if any span has status 'error'.")
    parser.add_argument("--strict-tree", action="store_true", help="Fail if any parent_span_id is missing from the trace.")
    parser.add_argument("--allow-multi-trace", action="store_true", help="Allow multiple trace_id values in one file.")
    parser.add_argument("--format", choices=("text", "json"), default="text", help="Output format.")
    parser.add_argument("--self-test", action="store_true", help="Run hermetic self-test.")
    return parser


def _render_output(payload: dict[str, Any], fmt: str) -> None:
    if fmt == "json":
        print(json.dumps(payload, indent=2, ensure_ascii=False))
        return
    status = "PASS" if payload.get("passed") else "FAIL"
    msg = payload.get("message") or payload.get("error") or status
    print(f"[{status}] {msg}")
    for viol in payload.get("violations") or []:
        print(f"  - [{viol.get('type', 'violation')}] {viol.get('message', '')}")


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)

    if args.self_test:
        return run_self_test()

    trace_files: list[Path] = list(args.trace or [])
    if args.trace_path is not None:
        trace_files.append(args.trace_path)

    if trace_files and args.traces_dir is not None:
        err_payload = {
            "passed": False,
            "error": "Cannot combine --trace / positional trace_path with --traces-dir",
            "violations": [],
            "results": [],
        }
        _render_output(err_payload, args.format)
        return 2

    root = pack_root()
    schema_path = args.schema or (root / "core" / "contracts" / "schemas" / "agent-trace-span.json")
    traces_dir = None if trace_files else (args.traces_dir or (root / "core" / "observability" / "golden-traces"))

    disallow_errors = bool(args.disallow_error_spans and not args.allow_error_spans)

    rc, payload = evaluate_traces(
        trace_files=trace_files,
        traces_dir=traces_dir,
        schema_path=schema_path,
        baseline_path=args.baseline,
        rules_path=args.rules,
        contract_path=args.contract,
        max_tool_calls=args.max_tool_calls,
        max_tokens=args.max_tokens,
        max_cost_usd=args.max_cost_usd,
        disallow_error_spans=disallow_errors,
        strict_tree=args.strict_tree,
        allow_multi_trace=args.allow_multi_trace,
    )
    _render_output(payload, args.format)
    return rc


if __name__ == "__main__":
    sys.exit(main())
