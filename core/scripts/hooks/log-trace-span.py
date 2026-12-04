#!/usr/bin/env python3
"""Cursor/Antigravity/Claude hook: append OTel-compatible trace span JSON lines."""

from __future__ import annotations

import argparse
import json
import os
import sys
import tempfile
import uuid
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

try:
    from jsonschema import Draft202012Validator
except ImportError:  # pragma: no cover
    Draft202012Validator = None  # type: ignore[assignment]

if sys.platform == "win32":
    for _stream in (sys.stdout, sys.stderr):
        if hasattr(_stream, "reconfigure"):
            try:
                _stream.reconfigure(encoding="utf-8", errors="replace")
            except Exception:
                pass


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
    return Path(__file__).resolve().parents[3]


def _safe_int(val: Any, default: int = 0) -> int:
    try:
        if val is None or val == "":
            return default
        return int(val)
    except (TypeError, ValueError):
        return default


def _safe_optional_int(val: Any) -> int | None:
    if val is None or val == "":
        return None
    try:
        return int(val)
    except (TypeError, ValueError):
        return None


def _safe_optional_float(val: Any) -> float | None:
    if val is None or val == "":
        return None
    try:
        return float(val)
    except (TypeError, ValueError):
        return None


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


def get_pack_version() -> str:
    env = os.environ.get("AGENT_PACK_VERSION", "").strip()
    if env:
        return env
    v_file = pack_root() / "VERSION"
    if v_file.is_file():
        return v_file.read_text(encoding="utf-8").strip()
    return "5.12.0"


def is_disabled() -> bool:
    raw = os.environ.get("AGENT_DISABLED_HOOKS", "")
    disabled = {item.strip().lower().replace("_", "-") for item in raw.split(",") if item.strip()}
    return bool(disabled & {"log-trace-span", "trace-span", "all"})


def resolve_spans_dir(cli_dir: Path | None = None) -> Path:
    if cli_dir is not None:
        return cli_dir
    for env_key in ("AGENT_SPANS_DIR", "AGENT_TRACE_SPANS_DIR"):
        raw = os.environ.get(env_key, "").strip()
        if raw:
            return Path(raw)
    return pack_root() / "core" / "observability" / "spans"


def _read_stdin_payload() -> dict[str, Any]:
    if sys.stdin is None or sys.stdin.isatty():
        return {}
    try:
        fd = sys.stdin.fileno()
        if sys.platform == "win32":
            import ctypes
            from ctypes import wintypes
            import msvcrt

            handle = msvcrt.get_osfhandle(fd)
            kernel32 = ctypes.windll.kernel32
            ftype = kernel32.GetFileType(handle)
            if ftype == 1:  # FILE_TYPE_DISK
                raw = sys.stdin.read().strip()
            elif ftype == 3:  # FILE_TYPE_PIPE
                avail = wintypes.DWORD(0)
                ok = kernel32.PeekNamedPipe(handle, None, 0, None, ctypes.byref(avail), None)
                if ok and avail.value == 0:
                    import time

                    time.sleep(0.01)
                    ok = kernel32.PeekNamedPipe(handle, None, 0, None, ctypes.byref(avail), None)
                if not ok or avail.value == 0:
                    return {}
                raw = os.read(fd, min(avail.value, 1_048_576)).decode("utf-8", errors="replace").strip()
            else:
                return {}
        else:
            import select

            ready, _, _ = select.select([fd], [], [], 0.01)
            if not ready:
                return {}
            raw = os.read(fd, 1_048_576).decode("utf-8", errors="replace").strip()
        if not raw:
            return {}
        data = json.loads(raw)
        return data if isinstance(data, dict) else {}
    except Exception:
        return {}


def build_span(args: argparse.Namespace, stdin_data: dict[str, Any] | None = None) -> tuple[dict[str, Any], str]:
    payload = stdin_data or {}
    tool_input = payload.get("tool_input") if isinstance(payload.get("tool_input"), dict) else {}
    tool_resp = payload.get("tool_response") if isinstance(payload.get("tool_response"), dict) else {}

    role = os.environ.get("AGENT_ACTIVE_ROLE", "").strip() or "unknown"
    tool = (
        args.tool.strip()
        or os.environ.get("CURSOR_TOOL_NAME", "").strip()
        or os.environ.get("TOOL_NAME", "").strip()
        or str(payload.get("tool_name") or "").strip()
        or "tool"
    )
    hook_event = (
        args.hook.strip()
        or args.hook_event.strip()
        or os.environ.get("AGENT_HOOK_EVENT", "").strip()
        or os.environ.get("CURSOR_HOOK_EVENT", "").strip()
        or str(payload.get("hook_event_name") or "").strip()
        or "postToolUse"
    )
    tool_summary = os.environ.get("CURSOR_TOOL_SUMMARY", os.environ.get("TOOL_SUMMARY", ""))
    tool_action = os.environ.get("CURSOR_TOOL_ACTION", os.environ.get("TOOL_ACTION", ""))

    raw_file_path = (
        args.file_path.strip()
        or os.environ.get("CURSOR_FILE_PATH", "").strip()
        or os.environ.get("FILE_PATH", "").strip()
        or os.environ.get("TARGET_FILE", "").strip()
        or str(tool_input.get("file_path") or tool_input.get("path") or "").strip()
    )
    file_path = raw_file_path.replace("\\", "/") if raw_file_path else ""

    command = (
        args.command.strip()
        or os.environ.get("CURSOR_COMMAND", "").strip()
        or os.environ.get("TOOL_COMMAND", "").strip()
        or os.environ.get("COMMAND", "").strip()
        or str(tool_input.get("command") or "").strip()
    )

    exit_code = args.exit_code
    if exit_code is None:
        for env_key in ("AGENT_TOOL_EXIT_CODE", "TOOL_EXIT_CODE", "CURSOR_EXIT_CODE", "EXIT_CODE"):
            parsed = _safe_optional_int(os.environ.get(env_key))
            if parsed is not None:
                exit_code = parsed
                break
    if exit_code is None:
        exit_code = _safe_optional_int(tool_resp.get("exit_code") if "exit_code" in tool_resp else tool_resp.get("exitCode"))

    raw_status = os.environ.get("AGENT_TOOL_STATUS", "").strip().lower()
    if (exit_code is not None and exit_code != 0) or raw_status == "error":
        status = "error"
    elif raw_status in {"ok", "error", "unset"}:
        status = raw_status
    else:
        status = "ok"

    model = os.environ.get("AGENT_MODEL", os.environ.get("GEN_AI_MODEL", "")).strip()
    input_tokens = _safe_int(os.environ.get("GEN_AI_USAGE_INPUT_TOKENS"))
    output_tokens = _safe_int(os.environ.get("GEN_AI_USAGE_OUTPUT_TOKENS"))
    reasoning_tokens = _safe_int(os.environ.get("GEN_AI_USAGE_REASONING_TOKENS"))
    cache_read_tokens = _safe_int(os.environ.get("GEN_AI_USAGE_CACHE_READ_TOKENS"))
    cache_creation_tokens = _safe_int(os.environ.get("GEN_AI_USAGE_CACHE_CREATION_TOKENS"))
    explicit_total = _safe_optional_int(os.environ.get("GEN_AI_USAGE_TOTAL_TOKENS"))
    total_tokens = explicit_total if explicit_total is not None else (input_tokens + output_tokens)
    finish_reason = os.environ.get("GEN_AI_FINISH_REASON", "stop")

    explicit_cost = _safe_optional_float(
        os.environ.get("AGENT_COST_USD") or os.environ.get("GEN_AI_USAGE_COST_USD")
    )
    if explicit_cost is not None:
        cost_usd = round(explicit_cost, 6)
    elif input_tokens or output_tokens or cache_read_tokens or reasoning_tokens:
        cost_usd = calculate_cost_usd(model, input_tokens, output_tokens, cache_read_tokens, reasoning_tokens)
    else:
        cost_usd = 0.0

    raw_trace_id = (
        args.trace_id.strip()
        or os.environ.get("AGENT_TRACE_ID", "").strip()
        or str(payload.get("trace_id") or "").strip()
        or str(uuid.uuid4())
    )
    trace_id = raw_trace_id.replace("-", "")[:32].ljust(32, "0")
    span_id = str(uuid.uuid4()).replace("-", "")[:16]
    parent_span_id = os.environ.get("AGENT_PARENT_SPAN_ID", "").strip()
    now_iso = datetime.now(timezone.utc).isoformat()

    attributes: dict[str, Any] = {
        "hook": hook_event,
        "tool_name": tool,
        "tool.summary": tool_summary,
        "tool.action": tool_action,
        "gen_ai.response.finish_reasons": [finish_reason] if finish_reason else ["stop"],
        "agent.role": role,
        "total_tokens": total_tokens,
        "cost_usd": cost_usd,
    }
    if file_path:
        attributes["file_path"] = file_path
    if command:
        attributes["command"] = command
    if exit_code is not None:
        attributes["exit_code"] = exit_code
    if status == "error":
        attributes["error_type"] = os.environ.get("AGENT_ERROR_TYPE", "ToolExecutionError")
    if model:
        attributes["model"] = model
        attributes["gen_ai.request.model"] = model
    if input_tokens:
        attributes["input_tokens"] = input_tokens
        attributes["gen_ai.usage.input_tokens"] = input_tokens
    if output_tokens:
        attributes["output_tokens"] = output_tokens
        attributes["gen_ai.usage.output_tokens"] = output_tokens
    if reasoning_tokens:
        attributes["reasoning_tokens"] = reasoning_tokens
        attributes["gen_ai.usage.reasoning.output_tokens"] = reasoning_tokens
    if cache_read_tokens:
        attributes["cache_read_tokens"] = cache_read_tokens
        attributes["gen_ai.usage.cache_read.input_tokens"] = cache_read_tokens
    if cache_creation_tokens:
        attributes["cache_creation_tokens"] = cache_creation_tokens
        attributes["gen_ai.usage.cache_creation.input_tokens"] = cache_creation_tokens

    span: dict[str, Any] = {
        "trace_id": trace_id,
        "span_id": span_id,
        **({"parent_span_id": parent_span_id} if parent_span_id else {}),
        "span_kind": "INTERNAL",
        "role": role,
        "operation": tool,
        "start_time": now_iso,
        "end_time": now_iso,
        "status": status,
        "resource": {
            "service.name": "agent-skills",
            "service.version": get_pack_version(),
        },
        "attributes": attributes,
    }
    return span, trace_id


def _validate_span_against_schema(span: dict[str, Any]) -> None:
    for req in ("trace_id", "span_id", "role", "operation", "status"):
        assert req in span and isinstance(span[req], str) and span[req], f"missing {req}"
    assert span["status"] in {"ok", "error", "unset"}
    schema_file = pack_root() / "core" / "contracts" / "schemas" / "agent-trace-span.json"
    if Draft202012Validator is not None and schema_file.is_file():
        schema = json.loads(schema_file.read_text(encoding="utf-8"))
        Draft202012Validator(schema).validate(span)


def run_self_test() -> int:
    with tempfile.TemporaryDirectory() as tmp:
        spans_dir = Path(tmp) / "spans"
        saved = {
            k: os.environ.get(k)
            for k in (
                "AGENT_SPANS_DIR",
                "AGENT_TRACE_SPANS_DIR",
                "AGENT_TRACE_ID",
                "CURSOR_TOOL_NAME",
                "CURSOR_FILE_PATH",
                "CURSOR_COMMAND",
                "AGENT_TOOL_EXIT_CODE",
                "AGENT_MODEL",
                "GEN_AI_USAGE_INPUT_TOKENS",
                "GEN_AI_USAGE_OUTPUT_TOKENS",
            )
        }
        try:
            os.environ["AGENT_SPANS_DIR"] = str(spans_dir)
            os.environ["AGENT_TRACE_ID"] = ""
            os.environ["CURSOR_TOOL_NAME"] = "edit_file"
            os.environ["CURSOR_FILE_PATH"] = r"src\app.py"
            os.environ["CURSOR_COMMAND"] = ""
            os.environ["AGENT_TOOL_EXIT_CODE"] = "0"
            os.environ["AGENT_MODEL"] = "claude-3-7-sonnet"
            os.environ["GEN_AI_USAGE_INPUT_TOKENS"] = "1000"
            os.environ["GEN_AI_USAGE_OUTPUT_TOKENS"] = "500"

            ns = parse_args([])
            span_ok, tid_ok = build_span(ns)
            assert tid_ok != "0" * 32 and len(tid_ok) == 32
            assert span_ok["status"] == "ok"
            assert span_ok["attributes"]["file_path"] == "src/app.py"
            assert span_ok["attributes"]["total_tokens"] == 1500
            assert span_ok["attributes"]["cost_usd"] > 0.0
            _validate_span_against_schema(span_ok)

            os.environ["AGENT_TRACE_ID"] = tid_ok
            os.environ["CURSOR_TOOL_NAME"] = "run_terminal_cmd"
            os.environ["CURSOR_FILE_PATH"] = ""
            os.environ["CURSOR_COMMAND"] = "pytest tests/"
            os.environ["AGENT_TOOL_EXIT_CODE"] = "1"
            span_err, tid_err = build_span(ns)
            assert tid_err == tid_ok
            assert span_err["status"] == "error"
            assert span_err["attributes"]["exit_code"] == 1
            assert span_err["attributes"]["command"] == "pytest tests/"
            _validate_span_against_schema(span_err)

            out_dir = resolve_spans_dir(ns.spans_dir)
            out_dir.mkdir(parents=True, exist_ok=True)
            log_file = out_dir / f"{tid_ok}.jsonl"
            log_file.write_text(
                json.dumps(span_ok) + "\n" + json.dumps(span_err) + "\n",
                encoding="utf-8",
            )
            lines = [json.loads(line) for line in log_file.read_text(encoding="utf-8").splitlines() if line.strip()]
            assert len(lines) == 2 and lines[1]["status"] == "error"
        finally:
            for k, v in saved.items():
                if v is None:
                    os.environ.pop(k, None)
                else:
                    os.environ[k] = v

    print("log-trace-span self-test PASSED.")
    return 0


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Append OTel-compatible trace span JSON line.")
    parser.add_argument("--hook", default="")
    parser.add_argument("--hook-event", default="")
    parser.add_argument("--tool", default="")
    parser.add_argument("--command", default="")
    parser.add_argument("--file-path", default="")
    parser.add_argument("--exit-code", type=int, default=None)
    parser.add_argument("--trace-id", default="")
    parser.add_argument("--spans-dir", type=Path, default=None)
    parser.add_argument("--self-test", action="store_true")
    return parser.parse_args(argv)


def main(argv: list[str] | None = None) -> int:
    args = parse_args(argv)
    if args.self_test:
        return run_self_test()
    if is_disabled():
        return 0

    stdin_data = _read_stdin_payload()
    span, trace_id = build_span(args, stdin_data)
    log_dir = resolve_spans_dir(args.spans_dir)
    log_dir.mkdir(parents=True, exist_ok=True)
    log_file = log_dir / f"{trace_id}.jsonl"
    with log_file.open("a", encoding="utf-8") as fh:
        fh.write(json.dumps(span, ensure_ascii=False) + "\n")
    return 0


if __name__ == "__main__":
    sys.exit(main())
