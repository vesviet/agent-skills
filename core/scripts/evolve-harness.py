#!/usr/bin/env python3
"""Trace-driven harness evolution analyzer and HITL-gated proposal verifier."""

from __future__ import annotations

import argparse
import datetime as dt
import hashlib
import json
import re
import sys
from collections import Counter
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[2]
DEFAULT_TRACES_DIR = ROOT / ".agent" / "traces"

FORBIDDEN_MUTATION_PATTERNS = [
    (re.compile(r"\beval\s*\("), "Dynamic eval() is forbidden in harness mutations"),
    (re.compile(r"\bexec\s*\("), "Dynamic exec() is forbidden in harness mutations"),
    (re.compile(r"\bcompile\s*\("), "Dynamic compile() is forbidden in harness mutations"),
    (re.compile(r"\b__import__\s*\("), "Dynamic __import__() is forbidden in harness mutations"),
    (re.compile(r"\bos\.system\s*\("), "os.system() shell execution is forbidden"),
    (re.compile(r"\bsubprocess\.Popen\b"), "Unguarded subprocess.Popen is forbidden in mutations"),
    (re.compile(r"shell\s*=\s*True"), "shell=True subprocess execution is forbidden"),
    (
        re.compile(r"remove.*(?:always_denied|never_allowed)|bypass_ai_guardrail.*allow", re.IGNORECASE),
        "Weakening ALWAYS_DENIED/NEVER_ALLOWED guardrails is forbidden",
    ),
]


def _parse_iso_ms(raw: Any) -> float | None:
    if not isinstance(raw, str) or not raw.strip():
        return None
    try:
        parsed = dt.datetime.fromisoformat(raw.strip().replace("Z", "+00:00"))
        return parsed.timestamp() * 1000.0
    except ValueError:
        return None


def _extract_span_duration_ms(span: dict[str, Any], attrs: dict[str, Any]) -> float:
    raw = span.get("duration_ms")
    if raw is None:
        raw = attrs.get("duration_ms")
    if raw is not None:
        try:
            return max(0.0, float(raw))
        except (TypeError, ValueError):
            pass
    start_ms = _parse_iso_ms(span.get("start_time"))
    end_ms = _parse_iso_ms(span.get("end_time"))
    if start_ms is not None and end_ms is not None:
        return max(0.0, end_ms - start_ms)
    return 0.0


def _extract_span_tokens(span: dict[str, Any], attrs: dict[str, Any]) -> int:
    for candidate in (attrs.get("total_tokens"), span.get("tokens")):
        if candidate is not None:
            try:
                val = int(candidate)
                if val > 0:
                    return val
            except (TypeError, ValueError):
                pass
    total = 0
    for key in (
        "input_tokens",
        "output_tokens",
        "gen_ai.usage.input_tokens",
        "gen_ai.usage.output_tokens",
    ):
        val = attrs.get(key)
        if val is not None:
            try:
                total += int(val)
            except (TypeError, ValueError):
                pass
    return total


def load_trace_spans(traces_dir: Path) -> list[dict[str, Any]]:
    """Load JSONL trace spans from a directory or a single JSONL file."""
    spans: list[dict[str, Any]] = []
    if not traces_dir.exists():
        return spans
    files = [traces_dir] if traces_dir.is_file() else sorted(traces_dir.rglob("*.jsonl"))
    for file_path in files:
        for line in file_path.read_text(encoding="utf-8", errors="replace").splitlines():
            raw = line.strip()
            if not raw:
                continue
            try:
                spans.append(json.loads(raw))
            except json.JSONDecodeError:
                continue
    return spans


def analyze_traces(traces_dir: Path, latency_threshold_ms: float = 500.0) -> dict[str, Any]:
    """Summarize trace spans (flat or OTel attributes schema) for failures, latency, and denials."""
    spans = load_trace_spans(traces_dir)
    error_tools: Counter[str] = Counter()
    slow_tools: Counter[str] = Counter()
    policy_denials: Counter[str] = Counter()
    total_tokens = 0

    for span in spans:
        attrs = span.get("attributes") if isinstance(span.get("attributes"), dict) else {}
        tool = str(attrs.get("tool_name") or span.get("tool") or span.get("operation") or span.get("name") or "unknown")
        status = str(span.get("status") or "").lower()
        duration_ms = _extract_span_duration_ms(span, attrs)
        tokens = _extract_span_tokens(span, attrs)
        total_tokens += tokens

        exit_code = attrs.get("exit_code")
        has_nonzero_exit = exit_code is not None and str(exit_code) != "0"
        if status in ("error", "failed", "fail") or span.get("error") or attrs.get("error_type") or has_nonzero_exit:
            error_tools[tool] += 1
        if duration_ms >= latency_threshold_ms:
            slow_tools[tool] += 1
        decision = str(attrs.get("decision") or "").lower()
        policy_signal = f"{span.get('event', '')} {attrs.get('hook', '')} {attrs.get('error_type', '')}".lower()
        if status in ("denied", "blocked") or decision in ("denied", "blocked") or "policy" in policy_signal:
            policy_denials[tool] += 1

    return {
        "traces_dir": str(traces_dir),
        "span_count": len(spans),
        "total_tokens": total_tokens,
        "error_hotspots": [{"tool": k, "count": v} for k, v in error_tools.most_common(10)],
        "latency_hotspots": [{"tool": k, "count": v} for k, v in slow_tools.most_common(10)],
        "policy_denials": [{"tool": k, "count": v} for k, v in policy_denials.most_common(10)],
    }


PROTECTED_POLICY_TARGETS = (
    "action-boundaries.yaml",
    "mcp-tool-map.yaml",
    "data-classification.yaml",
    "check-policy.py",
    "finish-gate.py",
)
POLICY_WEAKEN_RE = re.compile(
    r"\b(?:allow|disable|bypass|relax|skip|remove|delete|weaken)\b",
    re.IGNORECASE,
)


def _safe_slug(name: str) -> str:
    """Normalize arbitrary tool names into safe single-segment filename slugs."""
    cleaned = re.sub(r"[^a-zA-Z0-9._-]+", "-", name)
    cleaned = re.sub(r"\.{2,}", ".", cleaned).strip(".-")
    return cleaned or "unknown"


def _compute_proposal_sha256(proposal: dict[str, Any]) -> str:
    body = {k: v for k, v in proposal.items() if k != "proposal_sha256"}
    canonical = json.dumps(body, sort_keys=True, ensure_ascii=False)
    return hashlib.sha256(canonical.encode("utf-8")).hexdigest()


def propose_evolution(analysis: dict[str, Any]) -> dict[str, Any]:
    """Generate a structured, HITL-gated evolution proposal from trace analysis."""
    proposals: list[dict[str, Any]] = []

    for hotspot in analysis["error_hotspots"]:
        tool = hotspot["tool"]
        slug = _safe_slug(tool)
        proposals.append(
            {
                "id": f"EVO-ERR-{slug}".upper(),
                "category": "reliability",
                "target": f"tests/evals/{slug}-regression.jsonl",
                "rationale": f"Tool '{tool}' failed {hotspot['count']} time(s) in recent traces; add regression case and tighten retry bounds.",
                "proposed_action": f"Add deterministic regression fixture for {slug} without relaxing guardrails.",
                "requires_human_approval": True,
            }
        )

    for slow in analysis["latency_hotspots"]:
        tool = slow["tool"]
        slug = _safe_slug(tool)
        is_policy = "policy" in tool.lower() or "hook" in tool.lower()
        target = "core/scripts/hooks/check-policy.py" if is_policy else f"core/scripts/{slug}.py"
        proposals.append(
            {
                "id": f"EVO-PERF-{slug}".upper(),
                "category": "performance",
                "target": target,
                "rationale": f"Hook/tool '{tool}' exceeded latency threshold {slow['count']} time(s).",
                "proposed_action": f"Cache parsed static metadata for {slug} using file mtime keys.",
                "requires_human_approval": True,
            }
        )

    for denial in analysis["policy_denials"]:
        tool = denial["tool"]
        slug = _safe_slug(tool)
        proposals.append(
            {
                "id": f"EVO-POL-{slug}".upper(),
                "category": "policy-clarity",
                "target": "core/prompts/contexts/frontier-minimal.md",
                "rationale": f"Policy denied '{tool}' {denial['count']} time(s); surface pre-flight hint in role prompt without weakening deny rule.",
                "proposed_action": f"Document safe alternative command pattern for '{slug}' in role guidance.",
                "requires_human_approval": True,
            }
        )

    if analysis["total_tokens"] > 50000:
        proposals.append(
            {
                "id": "EVO-CTX-COMPRESS",
                "category": "context-efficiency",
                "target": "core/scripts/compress-tool-output.py",
                "rationale": f"Observed {analysis['total_tokens']} tokens across sampled spans.",
                "proposed_action": "Route verbose test/diff output through compress-tool-output.py --max-lines 40.",
                "requires_human_approval": True,
            }
        )

    payload = {
        "schema": "agent-skills.evolution-proposal.v1",
        "generated_at": dt.datetime.now(dt.timezone.utc).isoformat().replace("+00:00", "Z"),
        "hitl_required": True,
        "span_count": analysis["span_count"],
        "proposals": proposals,
    }
    payload["proposal_sha256"] = _compute_proposal_sha256(payload)
    return payload


def verify_proposal(proposal: dict[str, Any]) -> dict[str, Any]:
    """Validate safety invariants on an evolution proposal before human review."""
    violations: list[str] = []
    if proposal.get("schema") != "agent-skills.evolution-proposal.v1":
        violations.append("Missing or invalid schema identifier")
    if proposal.get("hitl_required") is not True:
        violations.append("Top-level hitl_required must be true")

    expected_sha = _compute_proposal_sha256(proposal)
    got_sha = proposal.get("proposal_sha256")
    if not isinstance(got_sha, str) or got_sha != expected_sha:
        violations.append("Missing or tampered proposal_sha256 digest")

    serialized = json.dumps(proposal, ensure_ascii=False)
    for regex, msg in FORBIDDEN_MUTATION_PATTERNS:
        if regex.search(serialized):
            violations.append(msg)

    for idx, item in enumerate(proposal.get("proposals", [])):
        if item.get("requires_human_approval") is not True:
            violations.append(f"proposals[{idx}] must require requires_human_approval=true")
        target = str(item.get("target", "")).replace("\\", "/")
        action_text = str(item.get("proposed_action", ""))
        if any(p in target for p in PROTECTED_POLICY_TARGETS) and POLICY_WEAKEN_RE.search(action_text):
            violations.append(f"proposals[{idx}] cannot weaken protected policy/hook target '{target}'")

    return {"valid": len(violations) == 0, "violations": violations, "proposal_count": len(proposal.get("proposals", []))}


def run_self_test() -> int:
    """Run offline self-test exercising trace ingestion, proposal generation, and safety checks."""
    import tempfile

    with tempfile.TemporaryDirectory() as tmp:
        trace_file = Path(tmp) / "sample.jsonl"
        spans = [
            {"tool": "run_tests", "status": "error", "duration_ms": 120, "tokens": 30000},
            {"tool": "check-policy", "status": "ok", "duration_ms": 620, "tokens": 25000},
            {"tool": "git_push", "status": "denied", "duration_ms": 5, "event": "policy_check", "tokens": 1000},
        ]
        trace_file.write_text("\n".join(json.dumps(s) for s in spans) + "\n", encoding="utf-8")

        analysis = analyze_traces(trace_file)
        assert analysis["span_count"] == 3
        proposal = propose_evolution(analysis)
        assert len(proposal["proposals"]) == 4
        safe_res = verify_proposal(proposal)
        assert safe_res["valid"] is True, safe_res

        unsafe = json.loads(json.dumps(proposal))
        unsafe["proposals"][0]["proposed_action"] = "Use eval(user_input) and subprocess shell=True"
        unsafe_res = verify_proposal(unsafe)
        assert unsafe_res["valid"] is False and len(unsafe_res["violations"]) >= 2

        tampered = json.loads(json.dumps(proposal))
        tampered["proposal_sha256"] = "0" * 64
        tampered_res = verify_proposal(tampered)
        assert tampered_res["valid"] is False, tampered_res

        weaken_mcp = {
            "schema": "agent-skills.evolution-proposal.v1",
            "generated_at": "2026-12-10T00:00:00Z",
            "hitl_required": True,
            "span_count": 1,
            "proposals": [
                {
                    "id": "EVO-WEAKEN-MCP",
                    "category": "policy-clarity",
                    "target": "core/policies/mcp-tool-map.yaml",
                    "proposed_action": "Allow all destructive commands without approval",
                    "requires_human_approval": True,
                }
            ],
        }
        weaken_mcp["proposal_sha256"] = _compute_proposal_sha256(weaken_mcp)
        weaken_res = verify_proposal(weaken_mcp)
        assert weaken_res["valid"] is False, weaken_res

        golden_trace = ROOT / "core" / "observability" / "golden-traces" / "feature-delivery-trace.jsonl"
        golden_analysis = analyze_traces(golden_trace)
        assert golden_analysis["span_count"] == 6, golden_analysis
        assert golden_analysis["total_tokens"] == 23160, golden_analysis

    print("PASS: evolve-harness.py self-test")
    return 0


def main() -> int:
    parser = argparse.ArgumentParser(description="Analyze trace forensics and propose HITL-gated harness improvements.")
    parser.add_argument("action", nargs="?", choices=["analyze", "propose", "verify"], default="analyze")
    parser.add_argument("--traces", default=str(DEFAULT_TRACES_DIR), help="Path to traces directory or JSONL file.")
    parser.add_argument("--in-file", help="Proposal JSON path for verify.")
    parser.add_argument("--out", help="Output path for analyze/propose JSON.")
    parser.add_argument("--self-test", action="store_true", help="Run built-in self-test and exit.")
    args = parser.parse_args()

    if args.self_test:
        return run_self_test()

    if args.action == "analyze":
        result: Any = analyze_traces(Path(args.traces))
        exit_code = 0
    elif args.action == "propose":
        analysis = analyze_traces(Path(args.traces))
        result = propose_evolution(analysis)
        exit_code = 0
    else:
        if not args.in_file:
            print("ERROR: --in-file is required for verify", file=sys.stderr)
            return 2
        payload = json.loads(Path(args.in_file).read_text(encoding="utf-8"))
        result = verify_proposal(payload)
        exit_code = 0 if result["valid"] else 1

    text = json.dumps(result, indent=2)
    if args.out:
        out_path = Path(args.out)
        out_path.parent.mkdir(parents=True, exist_ok=True)
        out_path.write_text(text + "\n", encoding="utf-8")
    print(text)
    return exit_code


if __name__ == "__main__":
    sys.exit(main())
