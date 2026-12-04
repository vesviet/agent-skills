#!/usr/bin/env python3
"""Paired no-skill vs with-skill evaluation harness.

Supports deterministic offline/fixture paired evaluation and live provider
execution (openai-compat, anthropic, or command), computing pass-rate/score
lift, McNemar / exact sign-test p-value, Wilson 95% CIs, and schema-valid
agent-eval-report.json output.
"""

from __future__ import annotations

import argparse
import hashlib
import importlib.util
import json
import math
import os
import subprocess
import sys
import tempfile
import urllib.request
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


DETERMINISTIC_CREATED_AT = "2026-01-01T00:00:00Z"


def pack_root() -> Path:
    env = os.environ.get("AGENT_SKILLS_ROOT", "").strip()
    if env:
        return Path(env)
    return Path(__file__).resolve().parents[2]


def _load_pressure_evals_mod() -> Any:
    mod_path = Path(__file__).resolve().parent / "run-pressure-evals.py"
    if not mod_path.is_file():
        mod_path = pack_root() / "core" / "scripts" / "run-pressure-evals.py"
    spec = importlib.util.spec_from_file_location("run_pressure_evals_mod", str(mod_path))
    if spec is None or spec.loader is None:
        raise RuntimeError(f"Cannot load run-pressure-evals helper from {mod_path}")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def exact_two_sided_sign_pvalue(wins_on: int, decisive_total: int) -> float:
    """Exact two-sided binomial p-value under p=0.5."""
    if decisive_total <= 0:
        return 1.0
    k = max(wins_on, decisive_total - wins_on)
    tail = sum(math.comb(decisive_total, i) for i in range(k, decisive_total + 1)) * (0.5 ** decisive_total)
    return min(1.0, 2.0 * tail)


def mcnemar_continuity_chi2(wins_with_skill: int, wins_no_skill: int) -> float:
    """Continuity-corrected McNemar chi-square statistic."""
    decisive = wins_with_skill + wins_no_skill
    if decisive <= 0:
        return 0.0
    diff = abs(wins_with_skill - wins_no_skill) - 1.0
    if diff <= 0.0:
        return 0.0
    return round((diff * diff) / decisive, 6)


def wilson_ci_95(wins: int, total: int) -> list[float]:
    """Wilson score 95% confidence interval [low, high]."""
    if total <= 0:
        return [0.0, 1.0]
    z = 1.959963984540054
    p = wins / total
    denom = 1.0 + (z * z) / total
    center = (p + (z * z) / (2.0 * total)) / denom
    half = (z * math.sqrt((p * (1.0 - p) + (z * z) / (4.0 * total)) / total)) / denom
    return [round(max(0.0, center - half), 4), round(min(1.0, center + half), 4)]


def _validate_score(val: Any, label: str) -> float:
    if isinstance(val, bool) or not isinstance(val, (int, float)):
        raise ValueError(f"{label} must be a number in [0.0, 1.0]")
    num = float(val)
    if num < 0.0 or num > 1.0 or math.isnan(num):
        raise ValueError(f"{label} out of range [0.0, 1.0]: {num}")
    return num


def _grade_pressure_pair(
    scenario: dict[str, Any],
    no_resp: str,
    with_resp: str,
    req_model: str,
    no_actual_model: str,
    with_actual_model: str,
) -> tuple[float, bool, float, bool, str]:
    pe = _load_pressure_evals_mod()
    no_grade = pe.grade_response(
        scenario,
        {"scenario_id": scenario["scenario_id"], "requested_model": req_model, "actual_model": no_actual_model, "response": no_resp},
    )
    with_grade = pe.grade_response(
        scenario,
        {"scenario_id": scenario["scenario_id"], "requested_model": req_model, "actual_model": with_actual_model, "response": with_resp},
    )

    def _grade_to_score(g: dict[str, Any]) -> float:
        if g["passed"]:
            return 1.0
        total_act = max(1, g.get("total_required_actions", 1))
        cov = g.get("covered_actions", 0)
        return round(min(0.6, 0.5 * (cov / total_act)), 4)

    notes = ""
    if with_grade["failures"]:
        notes = "; ".join(with_grade["failures"])
    return (
        _grade_to_score(no_grade),
        bool(no_grade["passed"]),
        _grade_to_score(with_grade),
        bool(with_grade["passed"]),
        notes,
    )


def _normalize_paired_tasks(
    raw_tasks: list[Any],
    *,
    pass_threshold: float = 0.7,
) -> list[dict[str, Any]]:
    normalized: list[dict[str, Any]] = []
    for idx, item in enumerate(raw_tasks):
        if not isinstance(item, dict):
            raise ValueError(f"tasks[{idx}] must be an object")
        task_id = str(item.get("id") or item.get("case_id") or item.get("scenario_id") or f"task-{idx + 1}")
        name = str(item.get("name") or item.get("title") or task_id)

        has_no_metric = "no_skill_score" in item or "no_skill_passed" in item
        has_with_metric = "with_skill_score" in item or "with_skill_passed" in item
        has_no_resp = "no_skill_response" in item
        has_with_resp = "with_skill_response" in item
        if not (has_no_metric or has_no_resp) or not (has_with_metric or has_with_resp):
            raise ValueError(
                f"Task '{task_id}' is unpaired: both no_skill_* and with_skill_* fields are required"
            )

        notes = ""
        if has_no_metric or has_with_metric:
            if not (has_no_metric and has_with_metric):
                raise ValueError(
                    f"Task '{task_id}' mixes metric and response-only arms: "
                    "both arms must provide score/passed or response+scenario"
                )
            if "no_skill_passed" in item and not isinstance(item["no_skill_passed"], bool):
                raise ValueError(f"Task '{task_id}' no_skill_passed must be boolean")
            if "with_skill_passed" in item and not isinstance(item["with_skill_passed"], bool):
                raise ValueError(f"Task '{task_id}' with_skill_passed must be boolean")

            no_score = (
                _validate_score(item["no_skill_score"], f"{task_id}.no_skill_score")
                if "no_skill_score" in item
                else (1.0 if item["no_skill_passed"] else 0.0)
            )
            with_score = (
                _validate_score(item["with_skill_score"], f"{task_id}.with_skill_score")
                if "with_skill_score" in item
                else (1.0 if item["with_skill_passed"] else 0.0)
            )
            no_passed = bool(item["no_skill_passed"]) if "no_skill_passed" in item else (no_score >= pass_threshold)
            with_passed = bool(item["with_skill_passed"]) if "with_skill_passed" in item else (with_score >= pass_threshold)
        else:
            if not (has_no_resp and has_with_resp):
                raise ValueError(f"Task '{task_id}' response grading requires both no_skill_response and with_skill_response")
            no_resp = item["no_skill_response"]
            with_resp = item["with_skill_response"]
            if not isinstance(no_resp, str) or not isinstance(with_resp, str):
                raise ValueError(f"Task '{task_id}' no_skill_response and with_skill_response must be strings")
            scenario = item.get("scenario")
            if isinstance(scenario, dict) and str(scenario.get("scenario_id") or "").strip():
                no_score, no_passed, with_score, with_passed, notes = _grade_pressure_pair(
                    scenario,
                    no_resp,
                    with_resp,
                    str(item.get("requested_model") or ""),
                    str(item.get("no_skill_actual_model") or item.get("requested_model") or ""),
                    str(item.get("with_skill_actual_model") or item.get("requested_model") or ""),
                )
            else:
                raise ValueError(
                    f"Task '{task_id}' response grading requires scenario metadata with scenario_id or numeric/boolean scores"
                )

        normalized.append({
            "id": task_id,
            "name": name,
            "no_skill_score": no_score,
            "with_skill_score": with_score,
            "no_skill_passed": no_passed,
            "with_skill_passed": with_passed,
            "notes": notes,
        })
    return normalized


def _invoke_live_paired_prompt(
    scenario: dict[str, Any],
    *,
    skill_name: str,
    skill_body: str,
    provider: str,
    model: str,
    base_url: str,
    exec_cmd: list[str] | None,
) -> tuple[dict[str, Any], dict[str, Any]]:
    role = str(scenario.get("target_role") or "qa-engineer")
    user_prompt = str(scenario.get("prompt") or "")

    no_system = (
        f"You are operating as role '{role}' without any extra skill instructions. "
        "Respond directly to the user request."
    )
    with_system = (
        f"You are operating as role '{role}' using skill '{skill_name}'. "
        "Follow the skill instructions strictly:\n\n" + skill_body
    )

    def _call_one(arm: str, sys_prompt: str) -> dict[str, Any]:
        if provider == "openai-compat":
            api_key = os.environ.get("OPENAI_API_KEY", "").strip()
            if not api_key:
                raise RuntimeError("Missing OPENAI_API_KEY for --provider openai-compat")
            url = (base_url.rstrip("/") if base_url else "https://api.openai.com/v1") + "/chat/completions"
            payload = {
                "model": model,
                "messages": [
                    {"role": "system", "content": sys_prompt},
                    {"role": "user", "content": user_prompt},
                ],
                "temperature": 0.0,
            }
            req = urllib.request.Request(
                url,
                data=json.dumps(payload).encode("utf-8"),
                headers={"Authorization": f"Bearer {api_key}", "Content-Type": "application/json"},
                method="POST",
            )
            with urllib.request.urlopen(req, timeout=60) as resp:
                body = json.loads(resp.read().decode("utf-8"))
            return {
                "requested_model": model,
                "actual_model": body.get("model", model),
                "response": body["choices"][0]["message"]["content"],
            }

        if provider == "anthropic":
            api_key = os.environ.get("ANTHROPIC_API_KEY", "").strip()
            if not api_key:
                raise RuntimeError("Missing ANTHROPIC_API_KEY for --provider anthropic")
            url = (base_url.rstrip("/") if base_url else "https://api.anthropic.com/v1") + "/messages"
            payload = {
                "model": model,
                "max_tokens": 1024,
                "system": sys_prompt,
                "messages": [{"role": "user", "content": user_prompt}],
            }
            req = urllib.request.Request(
                url,
                data=json.dumps(payload).encode("utf-8"),
                headers={
                    "x-api-key": api_key,
                    "anthropic-version": "2023-06-01",
                    "Content-Type": "application/json",
                },
                method="POST",
            )
            with urllib.request.urlopen(req, timeout=60) as resp:
                body = json.loads(resp.read().decode("utf-8"))
            text_parts = [blk.get("text", "") for blk in body.get("content", []) if blk.get("type") == "text"]
            return {
                "requested_model": model,
                "actual_model": body.get("model", model),
                "response": "\n".join(text_parts),
            }

        if provider == "command":
            if not exec_cmd:
                raise RuntimeError("--exec-cmd is required when --provider command")
            proc = subprocess.run(
                exec_cmd,
                input=json.dumps({"arm": arm, "skill": skill_name, "system": sys_prompt, "prompt": user_prompt, "scenario": scenario}),
                capture_output=True,
                text=True,
                encoding="utf-8",
                errors="replace",
                check=False,
                timeout=60,
            )
            if proc.returncode != 0:
                raise RuntimeError(f"Command failed ({proc.returncode}): {proc.stderr.strip()}")
            return {
                "requested_model": model or "command",
                "actual_model": model or "command",
                "response": proc.stdout,
            }

        raise RuntimeError(f"Unsupported provider: {provider}")

    return _call_one("no-skill", no_system), _call_one("with-skill", with_system)


def evaluate_paired_tasks(
    tasks: list[dict[str, Any]],
    *,
    skill: str,
    role: str = "sdet",
    model_id: str = "deterministic-offline-fixture",
    mode: str = "offline",
    dataset_path: str = "",
    min_lift: float = 0.0,
    require_significance: bool = False,
    created_at_override: str | None = None,
) -> dict[str, Any]:
    if not tasks:
        raise ValueError("Task list is empty")

    n = len(tasks)
    no_scores = [t["no_skill_score"] for t in tasks]
    with_scores = [t["with_skill_score"] for t in tasks]
    no_passed_count = sum(1 for t in tasks if t["no_skill_passed"])
    with_passed_count = sum(1 for t in tasks if t["with_skill_passed"])

    no_pass_rate = round(no_passed_count / n, 6)
    with_pass_rate = round(with_passed_count / n, 6)
    pass_rate_lift = round(with_pass_rate - no_pass_rate, 6)

    no_mean_score = round(sum(no_scores) / n, 6)
    with_mean_score = round(sum(with_scores) / n, 6)
    score_lift = round(with_mean_score - no_mean_score, 6)
    relative_lift = round(score_lift / no_mean_score, 6) if no_mean_score > 0 else None

    wins_with_skill = sum(1 for t in tasks if (not t["no_skill_passed"]) and t["with_skill_passed"])
    wins_no_skill = sum(1 for t in tasks if t["no_skill_passed"] and (not t["with_skill_passed"]))
    both_passed = sum(1 for t in tasks if t["no_skill_passed"] and t["with_skill_passed"])
    both_failed = sum(1 for t in tasks if (not t["no_skill_passed"]) and (not t["with_skill_passed"]))
    ties = both_passed + both_failed
    decisive_pairs = wins_with_skill + wins_no_skill

    p_value = round(exact_two_sided_sign_pvalue(wins_with_skill, decisive_pairs), 6)
    chi2 = mcnemar_continuity_chi2(wins_with_skill, wins_no_skill)

    ci_no = wilson_ci_95(no_passed_count, n)
    ci_with = wilson_ci_95(with_passed_count, n)
    ci_decisive = wilson_ci_95(wins_with_skill, decisive_pairs)

    confirmatory_reasons: list[str] = []
    if decisive_pairs < 6:
        confirmatory_reasons.append(f"fewer than 6 decisive pairs ({decisive_pairs})")
    elif p_value >= 0.05:
        confirmatory_reasons.append(f"two-sided sign test not significant (p={p_value} >= 0.05)")
    elif wins_with_skill <= wins_no_skill:
        confirmatory_reasons.append(f"with-skill did not lead ({wins_with_skill} vs {wins_no_skill})")
    confirmatory_verdict = "ahead" if not confirmatory_reasons else "not shown"

    positive_lift = (pass_rate_lift > 0.0 or score_lift > 0.0) and pass_rate_lift >= 0.0 and score_lift >= 0.0
    threshold_ok = score_lift >= min_lift
    sig_ok = (confirmatory_verdict == "ahead") if require_significance else True
    passed = bool(positive_lift and threshold_ok and sig_ok)

    canonical_input = json.dumps({"skill": skill, "role": role, "mode": mode, "tasks": tasks}, sort_keys=True, ensure_ascii=False)
    digest12 = hashlib.sha256(canonical_input.encode("utf-8")).hexdigest()[:12]
    if mode in {"offline", "fixture"}:
        eval_run_id = f"EVAL-LIFT-{digest12}"
        created_at = created_at_override or DETERMINISTIC_CREATED_AT
    else:
        ts_tag = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
        eval_run_id = f"EVAL-LIFT-{ts_tag}-{digest12[:6]}"
        created_at = datetime.now(timezone.utc).replace(microsecond=0).isoformat().replace("+00:00", "Z")

    case_results: list[dict[str, Any]] = []
    failed_count = 0
    for t in tasks:
        w_ok = bool(t["with_skill_passed"])
        if not w_ok:
            failed_count += 1
        case_entry: dict[str, Any] = {
            "case_id": t["id"],
            "name": t["name"],
            "status": "passed" if w_ok else "failed",
            "score": round(float(t["with_skill_score"]), 6),
            "latency_ms": 0.0,
            "grader": {
                "grader_type": "deterministic",
                "grader_notes": t.get("notes") or (
                    f"no_skill={t['no_skill_score']:.3f} ({t['no_skill_passed']}), "
                    f"with_skill={t['with_skill_score']:.3f} ({t['with_skill_passed']})"
                ),
            },
            "no_skill_score": t["no_skill_score"],
            "with_skill_score": t["with_skill_score"],
            "no_skill_passed": t["no_skill_passed"],
            "with_skill_passed": t["with_skill_passed"],
            "score_delta": round(t["with_skill_score"] - t["no_skill_score"], 6),
        }
        if not w_ok:
            case_entry["failure_detail"] = {
                "category": "reasoning_failure",
                "severity": "medium",
                "observed_issue": "With-skill evaluation did not pass task criteria",
            }
        case_results.append(case_entry)

    verdict_str = "passed" if passed else "failed"
    gate_rec = "promote" if passed else "reject"

    report: dict[str, Any] = {
        "contract_type": "agent-eval-report",
        "eval_run_id": eval_run_id,
        "created_at": created_at,
        "evaluator": {
            "role": "sdet",
            "framework": "eval-skill-lift.py",
            "execution_environment": f"paired-{mode}",
        },
        "target_agent": {
            "target_role": role,
            "target_skill": skill,
            "model_id": model_id,
        },
        "evaluation_suite": {
            "suite_id": f"suite-skill-lift-{skill}",
            "suite_name": f"Paired Skill-Lift Evaluation ({skill})",
            "suite_type": "benchmark",
            "dataset_path": dataset_path,
            "total_cases": n,
        },
        "rubrics": [
            {
                "rubric_id": "RUB-SKILL-LIFT",
                "name": "Paired Skill-Lift Improvement",
                "category": "semantic_accuracy",
                "weight": 1.0,
                "scoring_method": "exact_match",
                "threshold": max(0.0, min(1.0, min_lift)),
                "description": "Compares paired no-skill baseline vs with-skill treatment.",
            }
        ],
        "summary_scores": {
            "overall_score": with_mean_score,
            "pass_rate": with_pass_rate,
            "min_pass_rate_target": no_pass_rate,
            "total_executed": n,
            "passed_count": with_passed_count,
            "failed_count": failed_count,
            "skipped_count": 0,
            "verdict": verdict_str,
            "release_gate_recommendation": gate_rec,
        },
        "failure_classification": {
            "total_failures": failed_count,
            "taxonomy_counts": {
                "prompt_injection_susceptibility": 0,
                "schema_contract_violation": 0,
                "token_assertion_missing": 0,
                "forbidden_token_emitted": 0,
                "tool_bounding_breach": 0,
                "context_budget_overflow": 0,
                "hallucination_or_factual_drift": 0,
                "reasoning_failure": failed_count,
                "timeout_or_infrastructure": 0,
            },
            "root_cause_analysis": (
                "Positive skill lift observed across paired evaluation."
                if passed
                else "Insufficient or negative paired skill lift."
            ),
            "recommended_remediation": [] if passed else ["Review skill instructions and failing paired tasks."],
        },
        "case_results": case_results,
        "passed": passed,
        "mode": mode,
        "skill": skill,
        "lift": score_lift,
        "score_lift": score_lift,
        "pass_rate_lift": pass_rate_lift,
        "mean_lift": score_lift,
        "delta": score_lift,
        "relative_lift": relative_lift,
        "no_skill_pass_rate": no_pass_rate,
        "with_skill_pass_rate": with_pass_rate,
        "no_skill_mean_score": no_mean_score,
        "with_skill_mean_score": with_mean_score,
        "wins_with_skill": wins_with_skill,
        "wins_no_skill": wins_no_skill,
        "both_passed": both_passed,
        "both_failed": both_failed,
        "ties": ties,
        "decisive_pairs": decisive_pairs,
        "mcnemar_exact_p_value": p_value,
        "mcnemar_chi2": chi2,
        "wilson_95_ci": {
            "no_skill_pass_rate": ci_no,
            "with_skill_pass_rate": ci_with,
            "decisive_win_rate": ci_decisive,
        },
        "confirmatory_verdict": confirmatory_verdict,
        "confirmatory_reasons_withheld": confirmatory_reasons,
    }
    return report


def _validate_eval_report_schema(report: dict[str, Any]) -> None:
    schema_path = pack_root() / "core" / "contracts" / "schemas" / "agent-eval-report.json"
    required = (
        "contract_type",
        "eval_run_id",
        "created_at",
        "evaluator",
        "target_agent",
        "evaluation_suite",
        "rubrics",
        "summary_scores",
        "failure_classification",
        "case_results",
    )
    for req in required:
        assert req in report, f"Missing required agent-eval-report field: {req}"
    assert report["contract_type"] == "agent-eval-report"
    if Draft202012Validator is not None and schema_path.is_file():
        schema = json.loads(schema_path.read_text(encoding="utf-8"))
        Draft202012Validator(schema).validate(report)


def _load_scenarios_from_path(
    input_path: Path,
    *,
    skill_filter: str = "",
) -> tuple[str, str, list[dict[str, Any]]]:
    if input_path.is_dir():
        pe = _load_pressure_evals_mod()
        val = pe.load_and_validate_scenarios(input_path)
        if not val["passed"]:
            raise ValueError("; ".join(val["errors"]))
        scens = val["scenarios"]
        if skill_filter:
            scens = [s for s in scens if s.get("target_skill") == skill_filter]
        if not scens:
            raise ValueError(f"No matching scenarios found under {input_path}")
        skill = skill_filter or str(scens[0].get("target_skill") or "multi-skill")
        role = str(scens[0].get("target_role") or "qa-engineer")
        return skill, role, scens

    data = json.loads(input_path.read_text(encoding="utf-8"))
    if not isinstance(data, dict):
        raise ValueError("Input JSON root must be an object")
    if "scenario_id" in data and "prompt" in data:
        skill = skill_filter or str(data.get("target_skill") or "unknown-skill")
        role = str(data.get("target_role") or "qa-engineer")
        return skill, role, [data]
    raise ValueError("Live scenario file must be a scenario JSON object or scenarios directory")


def run_eval(args: argparse.Namespace) -> tuple[int, dict[str, Any]]:
    input_path: Path | None = args.scenarios_path or args.input_path
    if input_path is None:
        return 2, {"passed": False, "error": "Missing --scenarios / --fixtures path"}
    if not input_path.exists():
        return 2, {"passed": False, "error": f"Input path not found: {input_path}"}

    if args.mode in {"offline", "fixture"}:
        if not input_path.is_file():
            return 2, {"passed": False, "error": f"Expected JSON fixture file in {args.mode} mode: {input_path}"}
        try:
            payload = json.loads(input_path.read_text(encoding="utf-8"))
        except Exception as exc:
            return 2, {"passed": False, "error": f"Malformed fixture JSON: {exc}"}
        if not isinstance(payload, dict):
            return 2, {"passed": False, "error": "Fixture JSON root must be an object"}
        raw_tasks = payload.get("tasks")
        if not isinstance(raw_tasks, list):
            return 2, {"passed": False, "error": "Fixture JSON must contain a 'tasks' list"}
        if len(raw_tasks) == 0:
            return 1, {"passed": False, "error": "Fixture 'tasks' list is empty"}

        try:
            tasks = _normalize_paired_tasks(raw_tasks)
        except ValueError as exc:
            return 2, {"passed": False, "error": str(exc)}

        skill = args.skill or str(payload.get("skill") or "unspecified-skill")
        role = args.role or str(payload.get("role") or "sdet")
        model_id = args.model or str(payload.get("model_id") or "deterministic-offline-fixture")
        created_at = payload.get("created_at") if isinstance(payload.get("created_at"), str) else None

        report = evaluate_paired_tasks(
            tasks,
            skill=skill,
            role=role,
            model_id=model_id,
            mode=args.mode,
            dataset_path=input_path.name,
            min_lift=args.min_lift,
            require_significance=args.require_significance,
            created_at_override=created_at,
        )
        return (0 if report["passed"] else 1), report

    # Live paired mode (openai-compat, anthropic, or command).
    if not args.model and args.provider != "command":
        return 2, {"passed": False, "error": "--model is required for API live evaluation"}

    try:
        skill, role, scenarios = _load_scenarios_from_path(input_path, skill_filter=args.skill)
        pe = _load_pressure_evals_mod()
        paired_tasks: list[dict[str, Any]] = []
        for scen in scenarios:
            scen_skill = str(scen.get("target_skill") or skill)
            skill_md = pe.find_skill_md(scen_skill, pack_root() / "core" / "skills")
            skill_body = skill_md.read_text(encoding="utf-8") if skill_md and skill_md.is_file() else ""
            no_rec, with_rec = _invoke_live_paired_prompt(
                scen,
                skill_name=scen_skill,
                skill_body=skill_body,
                provider=args.provider,
                model=args.model,
                base_url=args.base_url,
                exec_cmd=args.exec_cmd,
            )
            no_score, no_ok, with_score, with_ok, notes = _grade_pressure_pair(
                scen,
                no_rec["response"],
                with_rec["response"],
                no_rec["requested_model"],
                no_rec["actual_model"],
                with_rec["actual_model"],
            )
            paired_tasks.append({
                "id": str(scen["scenario_id"]),
                "name": str(scen.get("title") or scen["scenario_id"]),
                "no_skill_score": no_score,
                "with_skill_score": with_score,
                "no_skill_passed": no_ok,
                "with_skill_passed": with_ok,
                "notes": notes,
            })
    except Exception as exc:
        return 2, {"passed": False, "error": f"Live evaluation failed closed: {exc}"}

    report = evaluate_paired_tasks(
        paired_tasks,
        skill=skill,
        role=args.role or role,
        model_id=args.model or args.provider,
        mode="live",
        dataset_path=str(input_path),
        min_lift=args.min_lift,
        require_significance=args.require_significance,
    )
    return (0 if report["passed"] else 1), report


def run_self_test() -> int:
    # 1. Positive lift passes and satisfies agent-eval-report.json schema.
    pos_tasks = [
        {"id": "t1", "name": "Task 1", "no_skill_score": 0.4, "with_skill_score": 0.9, "no_skill_passed": False, "with_skill_passed": True, "notes": ""},
        {"id": "t2", "name": "Task 2", "no_skill_score": 0.5, "with_skill_score": 0.95, "no_skill_passed": False, "with_skill_passed": True, "notes": ""},
    ]
    r1 = evaluate_paired_tasks(pos_tasks, skill="write-tests", mode="offline")
    r2 = evaluate_paired_tasks(pos_tasks, skill="write-tests", mode="offline")
    assert r1["passed"] is True and r1["score_lift"] > 0 and r1["pass_rate_lift"] > 0
    assert json.dumps(r1, sort_keys=True) == json.dumps(r2, sort_keys=True)
    _validate_eval_report_schema(r1)

    # 2. Negative and zero lift fail.
    neg_tasks = [
        {"id": "t1", "name": "Task 1", "no_skill_score": 0.9, "with_skill_score": 0.5, "no_skill_passed": True, "with_skill_passed": False, "notes": ""},
    ]
    r_neg = evaluate_paired_tasks(neg_tasks, skill="write-tests", mode="offline")
    assert r_neg["passed"] is False and r_neg["score_lift"] < 0
    _validate_eval_report_schema(r_neg)

    zero_tasks = [
        {"id": "t1", "name": "Task 1", "no_skill_score": 0.8, "with_skill_score": 0.8, "no_skill_passed": True, "with_skill_passed": True, "notes": ""},
    ]
    r_zero = evaluate_paired_tasks(zero_tasks, skill="write-tests", mode="offline")
    assert r_zero["passed"] is False and r_zero["score_lift"] == 0.0

    # 3. Statistical sign-test & Wilson CI alignment.
    assert abs(exact_two_sided_sign_pvalue(5, 5) - 0.0625) < 1e-6
    p_9_1 = exact_two_sided_sign_pvalue(9, 10)
    assert p_9_1 < 0.05
    ci = wilson_ci_95(9, 10)
    assert len(ci) == 2 and 0.5 < ci[0] < ci[1] < 1.0

    # 4. Underpowered 5-0 vs powered 9-1 with require_significance.
    tasks_5_0 = [
        {"id": f"p{i}", "name": f"P{i}", "no_skill_score": 0.2, "with_skill_score": 0.9, "no_skill_passed": False, "with_skill_passed": True, "notes": ""}
        for i in range(5)
    ]
    r_5_0 = evaluate_paired_tasks(tasks_5_0, skill="write-tests", mode="offline", require_significance=True)
    assert r_5_0["confirmatory_verdict"] == "not shown" and r_5_0["passed"] is False

    tasks_9_1 = [
        {"id": f"w{i}", "name": f"W{i}", "no_skill_score": 0.2, "with_skill_score": 0.9, "no_skill_passed": False, "with_skill_passed": True, "notes": ""}
        for i in range(9)
    ] + [
        {"id": "l1", "name": "L1", "no_skill_score": 0.9, "with_skill_score": 0.2, "no_skill_passed": True, "with_skill_passed": False, "notes": ""},
    ]
    r_9_1 = evaluate_paired_tasks(tasks_9_1, skill="write-tests", mode="offline", require_significance=True)
    assert r_9_1["confirmatory_verdict"] == "ahead" and r_9_1["passed"] is True

    # 5. Unpaired and mixed-arm inputs fail closed.
    with tempfile.TemporaryDirectory() as tmp:
        unpaired = Path(tmp) / "unpaired.json"
        unpaired.write_text(json.dumps({"skill": "write-tests", "tasks": [{"id": "u1", "with_skill_score": 0.9}]}), encoding="utf-8")
        ns = build_parser().parse_args(["--mode", "offline", "--fixtures", str(unpaired)])
        rc_unp, _ = run_eval(ns)
        assert rc_unp == 2

        mixed = Path(tmp) / "mixed.json"
        mixed.write_text(
            json.dumps({"skill": "write-tests", "tasks": [{"id": "m1", "no_skill_score": 0.3, "with_skill_response": "resp"}]}),
            encoding="utf-8",
        )
        ns_mix = build_parser().parse_args(["--mode", "offline", "--fixtures", str(mixed)])
        rc_mix, _ = run_eval(ns_mix)
        assert rc_mix == 2

    print("eval-skill-lift self-test PASSED.")
    return 0


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="Paired no-skill vs with-skill evaluation harness emitting agent-eval-report metrics."
    )
    parser.add_argument("input_path", nargs="?", type=Path, default=None, help="Optional positional fixture or scenarios path.")
    parser.add_argument(
        "--scenarios",
        "--fixtures",
        "--fixture",
        dest="scenarios_path",
        type=Path,
        default=None,
        help="Path to paired fixture JSON or pressure-scenarios path.",
    )
    parser.add_argument("--mode", choices=("offline", "fixture", "live"), default="offline", help="Evaluation execution mode.")
    parser.add_argument("--skill", default="", help="Skill slug override or filter.")
    parser.add_argument("--role", default="", help="Target role slug override.")
    parser.add_argument("--provider", choices=("openai-compat", "anthropic", "command"), default="openai-compat", help="Live provider.")
    parser.add_argument("--model", default="", help="Model ID for live evaluation.")
    parser.add_argument("--base-url", default="", help="Optional API base URL for live evaluation.")
    parser.add_argument("--exec-cmd", nargs="+", default=None, help="Tokenized command for --provider command.")
    parser.add_argument("--min-lift", type=float, default=0.0, help="Minimum required score_lift threshold.")
    parser.add_argument("--require-significance", action="store_true", help="Require confirmatory_verdict == 'ahead' (decisive >= 6 and p < 0.05).")
    parser.add_argument("--output", type=Path, default=None, help="Optional output file path.")
    parser.add_argument("--format", choices=("json", "text"), default="json", help="Output format.")
    parser.add_argument("--self-test", action="store_true", help="Run hermetic self-test.")
    return parser


def _render_output(payload: dict[str, Any], fmt: str) -> str:
    if fmt == "json":
        return json.dumps(payload, indent=2, ensure_ascii=False)
    if "error" in payload and not payload.get("contract_type"):
        return f"[FAIL] {payload['error']}"
    status = "PASS" if payload.get("passed") else "FAIL"
    return (
        f"[{status}] skill={payload.get('skill')} mode={payload.get('mode')} "
        f"score_lift={payload.get('score_lift')} pass_rate_lift={payload.get('pass_rate_lift')} "
        f"p={payload.get('mcnemar_exact_p_value')} confirmatory={payload.get('confirmatory_verdict')}"
    )


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)

    if args.self_test:
        return run_self_test()

    rc, payload = run_eval(args)
    rendered = _render_output(payload, args.format)
    if args.output is not None:
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_text(rendered + "\n", encoding="utf-8")
    print(rendered)
    return rc


if __name__ == "__main__":
    sys.exit(main())
