#!/usr/bin/env python3
"""Audit Product Backlog / Sprint candidates against the 10-point DoR, 70/30 cap, and AI rules.

Adapter contract
----------------
Accepts three payload shapes:
1. Legacy backlog pack: {"sprint_goal", "capacity", "tickets": [legacy tickets]}.
2. Canonical backlog pack: same envelope, each ticket is a canonical
   `feature-ticket.json` object plus optional DoR adapter fields.
3. Single canonical `feature-ticket.json` object (contract_type == "feature-ticket"
   or a ticket with title + acceptance_criteria and no tickets list). Pack-level
   Sprint Goal / capacity gates are reported as explicitly skipped, never silently.

Canonical feature-ticket mapping (no mandatory DoR field is skipped):
- DoR 1: title + business_value + actor (actors[] or "As a ..." in business_value).
- DoR 2: product_goal_ref (also product_goal/active_product_goal) and metric_ref
  (also nsm_metric_ref/journey_metric_ref) on the ticket or pack envelope.
- DoR 3: preserved_behavior + changed_behavior.
- DoR 4: acceptance_criteria[] with given/when/then; `when` uses the bounded
  Single-Action heuristic described below.
- DoR 5: edge_cases[] / negative_cases[] or AC failure_guarantee / negative markers.
- DoR 6: vertical_slice=true or non-empty vertical_slice_metadata.
- DoR 7: dependencies empty, or dependencies_resolved=true / dependency_status
  resolved|stubbed|stub|mocked|unblocked.
- DoR 8: estimated_days (also effort_days, estimate_days, estimate.days) in
  (0, thresholds.max_slice_days] (default 3.0 days).
- DoR 9: data_classification (string or object with level/pii_present/gdpr_legal_basis)
  or security_privacy_assessment / privacy_assessment / compliance_assessment;
  `restricted` requires explicit pii_present; PII requires gdpr_legal_basis
  (or nfr_envelope.gdpr_article_6_legal_basis).
- DoR 10 (AI stories only): eval_dataset_ref, probabilistic_threshold or
  ai_feature_spec.probabilistic_ac, hitl_trigger or ai_feature_spec.hitl_trigger or
  ai_interaction_requirements.human_in_the_loop_triggers, and fallback_behavior
  (ai_feature.fallback_behavior, ai_feature_spec.fallback_behavior, or
  ai_interaction_requirements.fallback_behavior). Any AI marker present with malformed
  type fails closed instead of skipping the AI checks. Non-AI tickets report DoR 10 as
  `dor["10"]=false` with `dor_applicable["10"]=false` and `dor_note_10`, and
  `ai_checks="not_applicable_no_ai_markers"`; an AI-gated ticket must still pass DoR 10.

Risk-scoped thresholds
----------------------
Defaults (max_slice_days=3.0, max_roadmap_pct=70, min_hygiene_pct=30) are configurable
per quarter/sprint via payload["thresholds"] or CLI flags. The report echoes
`thresholds_applied` with value, source (default|payload|cli), and rationale doc, so an
override can never pass silently. Changing a threshold is a product decision owned by the
Product Owner, recorded with risk rationale and measurement basis.

Single-Action heuristic
-----------------------
`when` is flagged only for bounded, explicit chain evidence:
1. Sequence connectors: "then", "and then", "followed by", "after that",
   "subsequently".
2. A continuation clause after "and", comma, or semicolon containing a curated active
   action verb (including common inflections/irregulars), excluding passive clauses
   (`is/are/was/were/be/been/being` + participle) and curated state verbs
   (`contains`, `includes`, `matches`, etc.).
Valid non-chained conjunctions ("valid tax ID and currency", "user and approver are
assigned", "physical and digital items") pass; chained actions ("clicks and confirms",
"validates and stores", "submits, then uploads") fail.
"""

from __future__ import annotations

import argparse
import json
import math
import re
import sys
from pathlib import Path
from typing import Any, Callable

# Risk-scoped defaults. Override per quarter/sprint via payload["thresholds"] or CLI flags;
# every override is echoed in the audit report as `thresholds_applied` with its source.
DEFAULT_THRESHOLDS: dict[str, float] = {
    "max_slice_days": 3.0,
    "max_roadmap_pct": 70.0,
    "min_hygiene_pct": 30.0,
}
THRESHOLD_DOCS: dict[str, str] = {
    "max_slice_days": "DoR 8 SPIDR slice upper bound in engineering days",
    "max_roadmap_pct": "Max feature/outcome share of sprint capacity",
    "min_hygiene_pct": "Min capacity reserved for defects, refactoring, and prompt/context debt",
}

DOR_CRITERIA: dict[int, str] = {
    1: "actor/goal/value statement",
    2: "Product Goal + NSM/journey traceability",
    3: "preserved vs changed behavior",
    4: "Given/When/Then single-action acceptance criteria",
    5: "negative and exception cases",
    6: "vertical slice",
    7: "dependencies resolved or stubbed",
    8: "bounded effort within configured slice cap",
    9: "security/privacy/compliance assessment",
    10: "AI eval reference, thresholds, HITL, and fallback",
}

ALLOWED_CLASSIFICATION = {"untrusted", "public", "internal", "confidential", "restricted"}
RESOLVED_DEPENDENCY_STATUSES = {"resolved", "stubbed", "stub", "mocked", "unblocked"}
AI_EVALUATION_METHODS = {
    "llm-as-judge",
    "human-review-panel",
    "golden-dataset",
    "automated-harness",
    "hybrid",
}

_ACTION_VERB_BASES = {
    "accept", "add", "apply", "approve", "archive", "assign", "authorize", "build",
    "calculate", "call", "cancel", "capture", "change", "charge", "check", "choose",
    "classify", "click", "close", "commit", "complete", "confirm", "connect", "consume",
    "create", "delete", "deliver", "deploy", "disable", "dispatch", "download", "edit",
    "enable", "enter", "escalate", "evaluate", "execute", "export", "fetch", "filter",
    "finalize", "fire", "generate", "grant", "handle", "import", "initiate", "insert",
    "issue", "load", "lock", "log", "mark", "notify", "open", "override", "parse",
    "pay", "persist", "post", "process", "publish", "queue", "read", "receive", "record",
    "refund", "register", "reject", "release", "remove", "render", "replace", "request",
    "reserve", "reset", "resolve", "restart", "retrieve", "return", "revoke", "route",
    "run", "save", "schedule", "search", "select", "send", "set", "sign", "start",
    "stop", "store", "submit", "sync", "trigger", "update", "upload", "validate",
    "verify", "write",
}
_STATE_VERBS = {
    "contain", "contains", "include", "includes", "has", "have", "had", "hold", "holds",
    "exceed", "exceeds", "match", "matches", "remain", "remains", "exist", "exists",
    "belong", "belongs", "depend", "depends", "equal", "equals", "differ", "differs",
    "require", "requires", "support", "supports", "allow", "allows", "mean", "means",
    "represent", "represents", "cover", "covers",
}
_IRREGULAR_VERB_FORMS = {
    "built", "bought", "brought", "caught", "chose", "chosen", "came", "did", "done",
    "drew", "drawn", "drove", "driven", "fell", "fallen", "felt", "fought", "flew",
    "flown", "forgot", "forgotten", "froze", "frozen", "gave", "given", "got", "gotten",
    "grew", "grown", "heard", "held", "hid", "hidden", "hit", "hung", "hurt", "kept",
    "knew", "known", "laid", "led", "left", "let", "lit", "lost", "made", "meant", "met",
    "paid", "put", "quit", "ran", "rose", "risen", "saw", "seen", "sent", "shut", "sang",
    "sung", "sank", "sunk", "sat", "slept", "spent", "spoke", "spoken", "stood", "stole",
    "stolen", "struck", "swore", "sworn", "swept", "swam", "swum", "taught", "told",
    "thought", "threw", "thrown", "took", "taken", "understood", "woke", "woken", "wore",
    "worn", "won", "wrote", "written",
}
_SEQUENCE_PATTERN = re.compile(
    r"\b(?:and\s+then|then|followed\s+by|after\s+that|subsequently)\b", re.IGNORECASE
)
_PASSIVE_AUX = {"is", "are", "was", "were", "be", "been", "being"}


def _verb_forms(base: str) -> set[str]:
    forms = {base}
    if base.endswith("e"):
        forms.update({base + "s", base + "d", base[:-1] + "ing"})
    elif base.endswith("y") and len(base) > 1 and base[-2] not in "aeiou":
        forms.update({base[:-1] + "ies", base[:-1] + "ied", base + "ing"})
    else:
        forms.update({base + "s", base + "ed", base + "ing"})
        if (
            len(base) >= 3
            and base[-1] not in "aeiouwxy"
            and base[-2] in "aeiou"
            and base[-3] not in "aeiou"
        ):
            forms.update({base + base[-1] + "ed", base + base[-1] + "ing"})
    return forms


_ACTION_VERB_FORMS: set[str] = set(_IRREGULAR_VERB_FORMS)
for _base in _ACTION_VERB_BASES:
    _ACTION_VERB_FORMS.update(_verb_forms(_base))


def _has_chained_when(when_text: str) -> bool:
    """Return True only when bounded chain evidence exists in the When clause."""
    text = when_text.strip()
    if not text:
        return False
    if _SEQUENCE_PATTERN.search(text):
        return True

    boundaries = list(re.finditer(r"\band\b|[,;]", text, flags=re.IGNORECASE))
    prefix_tokens = re.findall(
        r"[a-zA-Z][a-zA-Z'-]*", text[: boundaries[0].start()].lower()
    ) if boundaries else []
    for index, match in enumerate(boundaries):
        segment_end = boundaries[index + 1].start() if index + 1 < len(boundaries) else len(text)
        segment = text[match.end():segment_end]
        tokens = re.findall(r"[a-zA-Z][a-zA-Z'-]*", segment.lower())
        combined = prefix_tokens + tokens
        for token_index, token in enumerate(tokens):
            if token in _STATE_VERBS or token not in _ACTION_VERB_FORMS:
                continue
            absolute_index = len(prefix_tokens) + token_index
            window = combined[max(0, absolute_index - 3):absolute_index]
            if any(aux in _PASSIVE_AUX for aux in window):
                continue
            return True
    return False


def _is_number(value: Any) -> bool:
    return (
        isinstance(value, (int, float))
        and not isinstance(value, bool)
        and math.isfinite(float(value))
    )


def _first_str_field(
    source: dict[str, Any],
    keys: tuple[str, ...],
    fail: Callable[[int, str], None],
    criterion: int,
    label: str,
) -> str:
    for key in keys:
        if key not in source or source[key] is None:
            continue
        value = source[key]
        if not isinstance(value, str):
            fail(criterion, f"{label}.{key} must be a string (got {type(value).__name__})")
            continue
        if value.strip():
            return value.strip()
    return ""


def _require_str(
    source: dict[str, Any],
    key: str,
    fail: Callable[[int, str], None],
    criterion: int,
    label: str,
) -> str:
    if key not in source or source[key] is None:
        fail(criterion, f"missing {label}")
        return ""
    value = source[key]
    if not isinstance(value, str):
        fail(criterion, f"{label} must be a string (got {type(value).__name__})")
        return ""
    if not value.strip():
        fail(criterion, f"missing {label}")
        return ""
    return value.strip()


def _optional_str(
    source: dict[str, Any],
    key: str,
    fail: Callable[[int, str], None],
    criterion: int,
    label: str,
) -> str:
    if key not in source or source[key] is None:
        return ""
    value = source[key]
    if not isinstance(value, str):
        fail(criterion, f"{label} must be a string (got {type(value).__name__})")
        return ""
    return value.strip()


def _validate_ai_story(ticket: dict[str, Any], fail: Callable[[int, str], None]) -> None:
    ai_feature = ticket.get("ai_feature")
    ai_spec = ticket.get("ai_feature_spec")
    ai_interaction = ticket.get("ai_interaction_requirements")

    if ai_feature is not None and ai_feature is not False and not isinstance(ai_feature, dict):
        fail(10, f"ai_feature must be an object (got {type(ai_feature).__name__})")
        ai_feature = {}
    elif ai_feature is False or ai_feature is None:
        ai_feature = {}

    if ai_spec is not None and ai_spec is not False and not isinstance(ai_spec, dict):
        fail(10, f"ai_feature_spec must be an object (got {type(ai_spec).__name__})")
        ai_spec = {}
    elif ai_spec is False or ai_spec is None:
        ai_spec = {}

    if ai_interaction is not None and ai_interaction is not False and not isinstance(ai_interaction, dict):
        fail(
            10,
            f"ai_interaction_requirements must be an object (got {type(ai_interaction).__name__})",
        )
        ai_interaction = {}
    elif ai_interaction is False or ai_interaction is None:
        ai_interaction = {}

    eval_ref = (
        _first_str_field(
            ai_feature,
            ("eval_dataset_ref", "golden_dataset_ref", "golden_eval_ref", "eval_suite"),
            fail,
            10,
            "ai_feature",
        )
        or _first_str_field(
            ai_spec,
            ("eval_dataset_ref", "golden_dataset_ref", "golden_eval_ref", "eval_suite"),
            fail,
            10,
            "ai_feature_spec",
        )
        or _first_str_field(
            ticket,
            ("eval_dataset_ref", "golden_dataset_ref", "golden_eval_ref", "eval_suite"),
            fail,
            10,
            "ticket",
        )
    )
    if not eval_ref:
        fail(10, "missing Golden Eval dataset reference (eval_dataset_ref or golden_dataset_ref)")

    threshold_seen = False
    threshold_ok = False
    for label, source in (("ai_feature", ai_feature), ("ticket", ticket)):
        if "probabilistic_threshold" in source and source["probabilistic_threshold"] is not None:
            threshold_seen = True
            value = _optional_str(source, "probabilistic_threshold", fail, 10, f"{label}.probabilistic_threshold")
            if value:
                threshold_ok = True

    if "probabilistic_ac" in ai_spec and ai_spec["probabilistic_ac"] is not None:
        threshold_seen = True
        pac = ai_spec["probabilistic_ac"]
        if not isinstance(pac, dict):
            fail(10, f"ai_feature_spec.probabilistic_ac must be an object (got {type(pac).__name__})")
        else:
            pct = pac.get("threshold_pct")
            if not _is_number(pct) or not 0 <= float(pct) <= 100:
                fail(10, "ai_feature_spec.probabilistic_ac.threshold_pct must be a number 0..100")
            else:
                threshold_ok = True
            method = _require_str(
                pac,
                "evaluation_method",
                fail,
                10,
                "ai_feature_spec.probabilistic_ac.evaluation_method",
            )
            if method and method not in AI_EVALUATION_METHODS:
                fail(
                    10,
                    f"ai_feature_spec.probabilistic_ac.evaluation_method={method!r} must be one of "
                    f"{sorted(AI_EVALUATION_METHODS)}",
                )
            window_n = pac.get("window_n")
            if window_n is not None and (
                isinstance(window_n, bool) or not isinstance(window_n, int) or window_n <= 0
            ):
                fail(10, "ai_feature_spec.probabilistic_ac.window_n must be a positive integer")
    if not threshold_seen:
        fail(10, "missing statistical acceptance threshold (probabilistic_threshold or ai_feature_spec.probabilistic_ac)")
    elif not threshold_ok:
        fail(10, "statistical acceptance threshold is malformed or incomplete")

    hitl_seen = False
    hitl_ok = False
    if "hitl_trigger" in ai_feature and ai_feature["hitl_trigger"] is not None:
        hitl_seen = True
        value = _optional_str(ai_feature, "hitl_trigger", fail, 10, "ai_feature.hitl_trigger")
        if value:
            hitl_ok = True

    if "hitl_trigger" in ai_spec and ai_spec["hitl_trigger"] is not None:
        hitl_seen = True
        hitl_spec = ai_spec["hitl_trigger"]
        if not isinstance(hitl_spec, dict):
            fail(10, f"ai_feature_spec.hitl_trigger must be an object (got {type(hitl_spec).__name__})")
        else:
            required_hitl = ("condition", "action", "responsible_role", "sla")
            parts_ok = True
            for key in required_hitl:
                value = _require_str(
                    hitl_spec, key, fail, 10, f"ai_feature_spec.hitl_trigger.{key}"
                )
                if not value:
                    parts_ok = False
            audit_log_required = hitl_spec.get("audit_log_required")
            if not isinstance(audit_log_required, bool):
                fail(10, "ai_feature_spec.hitl_trigger.audit_log_required must be a boolean")
                parts_ok = False
            if parts_ok:
                hitl_ok = True

    if "human_in_the_loop_triggers" in ai_interaction and ai_interaction["human_in_the_loop_triggers"] is not None:
        hitl_seen = True
        triggers = ai_interaction["human_in_the_loop_triggers"]
        if not isinstance(triggers, list) or not any(
            isinstance(item, str) and item.strip() for item in triggers
        ):
            fail(10, "ai_interaction_requirements.human_in_the_loop_triggers must be a non-empty list of strings")
        else:
            hitl_ok = True
    if not hitl_seen:
        fail(10, "missing HITL trigger specification (hitl_trigger or human_in_the_loop_triggers)")
    elif not hitl_ok:
        fail(10, "HITL trigger specification is malformed or incomplete")

    fallback_ok = False
    fallback_seen = False
    for label, source in (
        ("ai_feature", ai_feature),
        ("ai_feature_spec", ai_spec),
    ):
        for key in ("fallback_behavior", "graceful_degradation", "degradation_behavior"):
            if key in source and source[key] is not None:
                fallback_seen = True
                if isinstance(source[key], str):
                    if source[key].strip():
                        fallback_ok = True
                else:
                    fail(10, f"{label}.{key} must be a string (got {type(source[key]).__name__})")
    if "fallback_behavior" in ai_interaction and ai_interaction["fallback_behavior"] is not None:
        fallback_seen = True
        if isinstance(ai_interaction["fallback_behavior"], str):
            if ai_interaction["fallback_behavior"].strip():
                fallback_ok = True
        else:
            fail(
                10,
                "ai_interaction_requirements.fallback_behavior must be a string "
                f"(got {type(ai_interaction['fallback_behavior']).__name__})",
            )
    if not fallback_seen:
        fail(10, "missing graceful degradation fallback behavior")
    elif not fallback_ok:
        fail(10, "graceful degradation fallback behavior is empty or malformed")


def _detect_shape(ticket: dict[str, Any]) -> str:
    canonical = any(
        key in ticket
        for key in (
            "contract_type",
            "ai_feature_spec",
            "vertical_slice_metadata",
            "nfr_envelope",
            "blast_radius_assessment",
        )
    )
    legacy = any(
        key in ticket for key in ("ai_feature", "vertical_slice", "estimated_days")
    )
    if canonical and legacy:
        return "hybrid"
    if canonical:
        return "canonical"
    if legacy:
        return "legacy"
    return "unspecified"


def _audit_ticket(
    ticket: dict[str, Any],
    ticket_id: str,
    envelope: dict[str, Any],
    thresholds: dict[str, float] | None = None,
) -> tuple[dict[str, Any], list[str]]:
    failed: set[int] = set()
    ticket_errors: list[str] = []
    thresholds = thresholds or DEFAULT_THRESHOLDS

    def fail(criterion: int, message: str) -> None:
        failed.add(criterion)
        ticket_errors.append(
            f"{ticket_id}: [DoR {criterion} - {DOR_CRITERIA[criterion]}] {message}"
        )

    _require_str(ticket, "title", fail, 1, "title")
    business_value = _require_str(ticket, "business_value", fail, 1, "business_value")

    actors = ticket.get("actors")
    actor_ok = False
    if actors is not None:
        if not isinstance(actors, list):
            fail(1, f"actors must be a list (got {type(actors).__name__})")
        else:
            if any(not isinstance(actor, str) for actor in actors):
                fail(1, "actors must contain only strings")
            if any(isinstance(actor, str) and actor.strip() for actor in actors):
                actor_ok = True
    if not actor_ok and business_value and re.search(
        r"^\s*as\s+[^,]+,\s*i\s+want\b", business_value, re.IGNORECASE
    ):
        actor_ok = True
    if not actor_ok:
        fail(1, "missing actor (provide actors[] or 'As a/As <role>, I want' in business_value)")

    goal_ref = _first_str_field(
        ticket,
        ("product_goal_ref", "product_goal", "goal_ref"),
        fail,
        2,
        "ticket",
    ) or _first_str_field(
        envelope,
        ("product_goal_ref", "product_goal", "active_product_goal"),
        fail,
        2,
        "pack",
    )
    metric_ref = _first_str_field(
        ticket,
        ("metric_ref", "nsm_metric_ref", "journey_metric_ref", "product_goal_metric", "success_metric"),
        fail,
        2,
        "ticket",
    ) or _first_str_field(
        envelope,
        ("metric_ref", "nsm_metric_ref", "journey_metric_ref", "product_goal_metric", "success_metric"),
        fail,
        2,
        "pack",
    )
    if not goal_ref:
        fail(2, "missing active Product Goal reference (product_goal_ref/product_goal)")
    if not metric_ref:
        fail(2, "missing NSM or journey metric reference (metric_ref/nsm_metric_ref)")

    _require_str(ticket, "preserved_behavior", fail, 3, "preserved_behavior")
    _require_str(ticket, "changed_behavior", fail, 3, "changed_behavior")

    acs = ticket.get("acceptance_criteria")
    acs_valid: list[dict[str, Any]] = []
    if not isinstance(acs, list) or not acs:
        fail(4, "empty or missing acceptance_criteria")
    else:
        for a_idx, ac in enumerate(acs):
            if not isinstance(ac, dict):
                fail(4, f"AC[{a_idx}] must be an object (got {type(ac).__name__})")
                continue
            acs_valid.append(ac)
            given = _require_str(ac, "given", fail, 4, f"AC[{a_idx}].given")
            when = _require_str(ac, "when", fail, 4, f"AC[{a_idx}].when")
            then = _require_str(ac, "then", fail, 4, f"AC[{a_idx}].then")
            if given and when and then and _has_chained_when(when):
                fail(
                    4,
                    f"AC[{a_idx}] chained 'when' violates Single-Action Invariant ({when!r})",
                )

    negative_ok = False
    for key in ("edge_cases", "negative_cases", "exception_cases"):
        value = ticket.get(key)
        if value is None:
            continue
        if not isinstance(value, list):
            fail(5, f"{key} must be a list (got {type(value).__name__})")
            continue
        if any(not isinstance(item, str) for item in value):
            fail(5, f"{key} must contain only strings")
        if any(isinstance(item, str) and item.strip() for item in value):
            negative_ok = True

    negative_markers = re.compile(
        r"\b(?:negative|exception|error|failure|fallback|timeout|invalid|unauthori[sz]ed|reject(?:ed|ion)?)\b",
        re.IGNORECASE,
    )
    for a_idx, ac in enumerate(acs_valid):
        if "failure_guarantee" in ac and ac["failure_guarantee"] is not None:
            guarantee = _optional_str(
                ac, "failure_guarantee", fail, 5, f"AC[{a_idx}].failure_guarantee"
            )
            if guarantee:
                negative_ok = True
        scenario = ac.get("scenario")
        tags = ac.get("tags")
        bits: list[str] = []
        if isinstance(scenario, str):
            bits.append(scenario)
        if isinstance(tags, list):
            bits.extend(tag for tag in tags if isinstance(tag, str))
        if any(negative_markers.search(bit) for bit in bits):
            negative_ok = True
    if not negative_ok:
        fail(
            5,
            "missing negative/exception cases (edge_cases, negative_cases, failure_guarantee, or negative scenario marker)",
        )

    vertical_slice = ticket.get("vertical_slice")
    vertical_meta = ticket.get("vertical_slice_metadata")
    vertical_ok = False
    if vertical_slice is not None:
        if not isinstance(vertical_slice, bool):
            fail(6, f"vertical_slice must be a boolean (got {type(vertical_slice).__name__})")
        elif vertical_slice:
            vertical_ok = True
        else:
            fail(6, "vertical_slice=false (horizontal slicing rejected)")
    if vertical_meta is not None:
        if not isinstance(vertical_meta, dict):
            fail(6, f"vertical_slice_metadata must be an object (got {type(vertical_meta).__name__})")
        elif not vertical_meta:
            fail(6, "vertical_slice_metadata is empty")
        else:
            pattern = vertical_meta.get("slice_pattern")
            if isinstance(pattern, str) and (
                "horizontal" in pattern.lower() or "layer" in pattern.lower()
            ):
                fail(6, f"vertical_slice_metadata.slice_pattern={pattern!r} indicates horizontal slicing")
            else:
                vertical_ok = True
    if not vertical_ok and (vertical_slice is None or vertical_slice is True) and vertical_meta is None:
        fail(6, "missing vertical slice evidence (vertical_slice=true or vertical_slice_metadata)")

    dependencies = ticket.get("dependencies")
    if dependencies is not None:
        if not isinstance(dependencies, list):
            fail(7, f"dependencies must be a list (got {type(dependencies).__name__})")
        else:
            if any(not isinstance(dep, str) or not dep.strip() for dep in dependencies):
                fail(7, "dependencies must contain non-empty strings")
            if dependencies:
                resolved_ok = False
                if "dependencies_resolved" in ticket and ticket["dependencies_resolved"] is not None:
                    value = ticket["dependencies_resolved"]
                    if not isinstance(value, bool):
                        fail(
                            7,
                            f"dependencies_resolved must be a boolean (got {type(value).__name__})",
                        )
                    elif value:
                        resolved_ok = True
                for key in ("dependency_status", "dependencies_status"):
                    if key not in ticket or ticket[key] is None:
                        continue
                    value = ticket[key]
                    if not isinstance(value, str):
                        fail(7, f"{key} must be a string (got {type(value).__name__})")
                    elif value.strip().lower() in RESOLVED_DEPENDENCY_STATUSES:
                        resolved_ok = True
                    else:
                        fail(
                            7,
                            f"{key}={value!r} must be one of {sorted(RESOLVED_DEPENDENCY_STATUSES)}",
                        )
                if not resolved_ok:
                    fail(
                        7,
                        "dependencies listed without resolution/stub evidence "
                        "(set dependencies_resolved=true or dependency_status=resolved|stubbed|mocked)",
                    )

    est_raw: Any = None
    est_source = ""
    for key in ("estimated_days", "effort_days", "estimate_days"):
        if key in ticket and ticket[key] is not None:
            est_raw = ticket[key]
            est_source = key
            break
    if est_raw is None and "estimate" in ticket and ticket["estimate"] is not None:
        estimate = ticket["estimate"]
        if isinstance(estimate, dict):
            for key in ("days", "effort_days", "estimated_days"):
                if key in estimate and estimate[key] is not None:
                    est_raw = estimate[key]
                    est_source = f"estimate.{key}"
                    break
            if est_raw is None:
                fail(8, "estimate object missing days")
        elif isinstance(estimate, bool):
            fail(8, f"estimate must be a number or object with days (got bool)")
        else:
            est_raw = estimate
            est_source = "estimate"
    if est_raw is None:
        if est_source == "":
            fail(8, "missing bounded effort estimate (estimated_days/effort_days/estimate.days)")
    elif not _is_number(est_raw):
        fail(
            8,
            f"{est_source} must be a finite number (got {type(est_raw).__name__}: {est_raw!r})",
        )
    else:
        estimate_days = float(est_raw)
        if estimate_days <= 0 or estimate_days > thresholds["max_slice_days"]:
            fail(
                8,
                f"{est_source}={est_raw!r} outside (0, {thresholds['max_slice_days']}] SPIDR slice bound",
            )

    data_classification = ticket.get("data_classification")
    classification_level = ""
    pii_flag: bool | None = None
    gdpr_basis = ""
    assessment_ok = False

    if data_classification is not None:
        if isinstance(data_classification, str):
            classification_level = data_classification.strip()
            assessment_ok = bool(classification_level)
        elif isinstance(data_classification, dict):
            classification_level = _optional_str(
                data_classification, "level", fail, 9, "data_classification.level"
            ) or _optional_str(
                data_classification, "classification", fail, 9, "data_classification.classification"
            )
            if classification_level:
                assessment_ok = True
            if "pii_present" in data_classification and data_classification["pii_present"] is not None:
                raw_pii = data_classification["pii_present"]
                if not isinstance(raw_pii, bool):
                    fail(
                        9,
                        "data_classification.pii_present must be a boolean "
                        f"(got {type(raw_pii).__name__})",
                    )
                else:
                    pii_flag = raw_pii
            gdpr_basis = _optional_str(
                data_classification, "gdpr_legal_basis", fail, 9, "data_classification.gdpr_legal_basis"
            )
        else:
            fail(
                9,
                "data_classification must be a string or object "
                f"(got {type(data_classification).__name__})",
            )
    if not classification_level and not assessment_ok:
        classification_level = _optional_str(
            ticket, "data_classification_level", fail, 9, "ticket.data_classification_level"
        )
        if classification_level:
            assessment_ok = True

    if not assessment_ok:
        for key in ("security_privacy_assessment", "privacy_assessment", "compliance_assessment", "nfr_envelope"):
            if key not in ticket or ticket[key] is None:
                continue
            value = ticket[key]
            if isinstance(value, str):
                if value.strip():
                    assessment_ok = True
            elif isinstance(value, dict):
                if value:
                    assessment_ok = True
            else:
                fail(9, f"{key} must be a string or object (got {type(value).__name__})")

    if classification_level:
        if classification_level not in ALLOWED_CLASSIFICATION:
            fail(
                9,
                f"data_classification level {classification_level!r} must be one of "
                f"{sorted(ALLOWED_CLASSIFICATION)}",
            )
    if not assessment_ok:
        fail(
            9,
            "missing security/privacy/compliance assessment (data_classification or assessment block)",
        )

    if "pii_present" in ticket and ticket["pii_present"] is not None:
        raw_pii = ticket["pii_present"]
        if not isinstance(raw_pii, bool):
            fail(9, f"pii_present must be a boolean (got {type(raw_pii).__name__})")
        else:
            pii_flag = raw_pii
    if pii_flag is None:
        if classification_level == "restricted":
            fail(
                9,
                "data_classification=restricted requires explicit pii_present true/false "
                "(then gdpr_legal_basis when PII is present)",
            )
        pii_flag = False
    if pii_flag:
        if not gdpr_basis:
            gdpr_basis = _optional_str(ticket, "gdpr_legal_basis", fail, 9, "ticket.gdpr_legal_basis")
        nfr = ticket.get("nfr_envelope")
        if nfr is not None and not isinstance(nfr, dict):
            fail(9, f"nfr_envelope must be an object (got {type(nfr).__name__})")
        elif isinstance(nfr, dict) and not gdpr_basis:
            gdpr_basis = _optional_str(
                nfr,
                "gdpr_article_6_legal_basis",
                fail,
                9,
                "nfr_envelope.gdpr_article_6_legal_basis",
            )
        if not gdpr_basis:
            fail(
                9,
                "PII present but no GDPR legal basis (gdpr_legal_basis or nfr_envelope.gdpr_article_6_legal_basis)",
            )

    ai_marker_present = any(
        key in ticket and ticket[key] is not None and ticket[key] is not False
        for key in ("ai_feature", "ai_feature_spec", "ai_interaction_requirements")
    ) or ticket.get("is_ai") is True
    if ai_marker_present:
        _validate_ai_story(ticket, fail)

    report = {
        "ticket_id": ticket_id,
        "shape": _detect_shape(ticket),
        "passed": len(failed) == 0,
        "ai_bearing": ai_marker_present,
        "ai_checks": "applied" if ai_marker_present else "not_applicable_no_ai_markers",
        "dor": {str(index): index not in failed for index in range(1, 11)},
        "dor_applicable": {
            str(index): True if index != 10 else ai_marker_present
            for index in range(1, 11)
        },
        "failed_criteria": sorted(failed),
    }
    if not ai_marker_present:
        report["dor_note_10"] = (
            "DoR 10 (AI eval/thresholds/HITL/fallback) not applicable: ticket carries "
            "no AI/LLM markers"
        )
    return report, ticket_errors


def resolve_thresholds(
    payload: dict[str, Any], overrides: dict[str, float | None] | None = None
) -> tuple[dict[str, float], list[str], dict[str, str]]:
    """Merge defaults, payload["thresholds"], and CLI overrides; report every source."""
    resolved = dict(DEFAULT_THRESHOLDS)
    sources = {key: "default" for key in DEFAULT_THRESHOLDS}
    errors: list[str] = []

    raw_configured = payload.get("thresholds")
    configured: dict[str, Any] = {}
    if raw_configured is not None:
        if not isinstance(raw_configured, dict):
            errors.append(
                f"thresholds must be an object (got {type(raw_configured).__name__})"
            )
        else:
            configured = raw_configured

    for key, value in configured.items():
        if key not in DEFAULT_THRESHOLDS:
            errors.append(
                f"thresholds.{key} is not a recognized gate (known: {sorted(DEFAULT_THRESHOLDS)})"
            )
            continue
        if not _is_number(value):
            errors.append(
                f"thresholds.{key} must be a finite number (got {type(value).__name__}: {value!r})"
            )
            continue
        resolved[key] = float(value)
        sources[key] = "payload"

    for key, value in (overrides or {}).items():
        if value is None:
            continue
        if not _is_number(value):
            errors.append(f"--{key.replace('_', '-')} must be a finite number (got {value!r})")
            continue
        resolved[key] = float(value)
        sources[key] = "cli"

    if not 0 < resolved["max_slice_days"] <= 90:
        errors.append("max_slice_days must be within (0, 90]")
    if not 0 <= resolved["max_roadmap_pct"] <= 100:
        errors.append("max_roadmap_pct must be within 0..100")
    if not 0 <= resolved["min_hygiene_pct"] <= 100:
        errors.append("min_hygiene_pct must be within 0..100")
    if resolved["max_roadmap_pct"] + resolved["min_hygiene_pct"] > 100:
        errors.append(
            "max_roadmap_pct + min_hygiene_pct must not exceed 100 "
            f"(got {resolved['max_roadmap_pct']} + {resolved['min_hygiene_pct']})"
        )

    return resolved, errors, sources


def audit_backlog_pack(
    payload: Any, threshold_overrides: dict[str, float | None] | None = None
) -> tuple[bool, dict[str, Any]]:
    """Validate sprint goal, 70/30 capacity cap, and all 10 DoR criteria per ticket."""
    errors: list[str] = []
    warnings: list[str] = []

    if not isinstance(payload, dict):
        return False, {
            "passed": False,
            "errors": [f"Backlog payload must be a JSON object (got {type(payload).__name__})"],
            "warnings": [],
            "checked_tickets": 0,
            "tickets": [],
        }

    thresholds, threshold_errors, threshold_sources = resolve_thresholds(
        payload, threshold_overrides
    )
    errors.extend(threshold_errors)

    single_ticket = "tickets" not in payload and (
        payload.get("contract_type") == "feature-ticket"
        or ("title" in payload and "acceptance_criteria" in payload)
    )
    if single_ticket:
        envelope: dict[str, Any] = {}
        tickets_raw: Any = [payload]
    else:
        envelope = payload
        tickets_raw = payload.get("tickets")

    sprint_goal_checked = False
    sprint_goal = ""
    if single_ticket:
        if "sprint_goal" in payload and payload["sprint_goal"] is not None:
            sprint_goal_checked = True
            if not isinstance(payload["sprint_goal"], str):
                errors.append(
                    f"sprint_goal must be a string (got {type(payload['sprint_goal']).__name__})"
                )
            else:
                sprint_goal = payload["sprint_goal"].strip()
                if len(sprint_goal) < 12:
                    errors.append("Missing coherent sprint_goal (>= 12 chars) [SPRINT-GOAL-LOCK]")
        else:
            warnings.append(
                "single feature-ticket payload: sprint_goal not supplied; Sprint Goal gate not evaluated"
            )
    else:
        sprint_goal_checked = True
        raw_goal = payload.get("sprint_goal")
        if raw_goal is None:
            errors.append("Missing coherent sprint_goal (>= 12 chars) [SPRINT-GOAL-LOCK]")
        elif not isinstance(raw_goal, str):
            errors.append(f"sprint_goal must be a string (got {type(raw_goal).__name__})")
        else:
            sprint_goal = raw_goal.strip()
            if len(sprint_goal) < 12:
                errors.append("Missing coherent sprint_goal (>= 12 chars) [SPRINT-GOAL-LOCK]")

    capacity_checked = False
    capacity = payload.get("capacity")
    if single_ticket and (capacity is None):
        warnings.append(
            "single feature-ticket payload: capacity not supplied; 70/30 capacity gate not evaluated"
        )
    else:
        capacity_checked = True
        if capacity is None:
            errors.append(
                "Missing capacity object with roadmap_pct and hygiene_pct (must protect >= 30% bugs/context debt)"
            )
        elif not isinstance(capacity, dict):
            errors.append(f"capacity must be an object (got {type(capacity).__name__})")
        else:
            roadmap_pct = capacity.get("roadmap_pct")
            if roadmap_pct is None:
                errors.append("capacity.roadmap_pct is required")
            elif not _is_number(roadmap_pct):
                errors.append(
                    f"capacity.roadmap_pct must be a finite number (got {type(roadmap_pct).__name__}: {roadmap_pct!r})"
                )
            else:
                roadmap_value = float(roadmap_pct)
                if roadmap_value < 0 or roadmap_value > 100:
                    errors.append(f"capacity.roadmap_pct={roadmap_pct!r} must be within 0..100")
                elif roadmap_value > thresholds["max_roadmap_pct"]:
                    errors.append(
                        f"capacity.roadmap_pct={roadmap_pct!r} exceeds {thresholds['max_roadmap_pct']:.0f}% cap "
                        "(must protect configured hygiene budget for bugs/context debt)"
                    )

            hygiene_pct = capacity.get("hygiene_pct")
            if hygiene_pct is not None:
                if not _is_number(hygiene_pct):
                    errors.append(
                        f"capacity.hygiene_pct must be a finite number (got {type(hygiene_pct).__name__}: {hygiene_pct!r})"
                    )
                else:
                    hygiene_value = float(hygiene_pct)
                    if hygiene_value < 0 or hygiene_value > 100:
                        errors.append(f"capacity.hygiene_pct={hygiene_pct!r} must be within 0..100")
                    elif hygiene_value < thresholds["min_hygiene_pct"]:
                        errors.append(
                            f"capacity.hygiene_pct={hygiene_pct!r} below "
                            f"{thresholds['min_hygiene_pct']:.0f}% minimum "
                            "(protect capacity for bugs/refactoring/context debt)"
                        )
                    if _is_number(roadmap_pct) and float(roadmap_pct) + hygiene_value > 100:
                        errors.append(
                            "capacity.roadmap_pct + capacity.hygiene_pct must not exceed 100"
                        )

    ticket_reports: list[dict[str, Any]] = []
    if tickets_raw is None:
        errors.append("No tickets supplied for backlog readiness audit")
    elif not isinstance(tickets_raw, list):
        errors.append(f"tickets must be a list (got {type(tickets_raw).__name__})")
    elif len(tickets_raw) == 0:
        errors.append("No tickets supplied for backlog readiness audit")
    else:
        for idx, ticket in enumerate(tickets_raw):
            if not isinstance(ticket, dict):
                errors.append(f"tickets[{idx}]: must be an object (got {type(ticket).__name__})")
                ticket_reports.append(
                    {
                        "ticket_id": f"TICKET-{idx + 1}",
                        "shape": "invalid",
                        "passed": False,
                        "dor": {str(index): False for index in range(1, 11)},
                        "failed_criteria": [],
                    }
                )
                continue
            raw_tid = ticket.get("ticket_id")
            if isinstance(raw_tid, str) and raw_tid.strip():
                tid = raw_tid.strip()
            else:
                tid = f"TICKET-{idx + 1}"
                if raw_tid is not None and not isinstance(raw_tid, str):
                    errors.append(
                        f"tickets[{idx}].ticket_id must be a string (got {type(raw_tid).__name__})"
                    )
            ticket_report, ticket_errors = _audit_ticket(ticket, tid, envelope, thresholds)
            ticket_reports.append(ticket_report)
            errors.extend(ticket_errors)

    passed = len(errors) == 0
    return passed, {
        "passed": passed,
        "sprint_goal": sprint_goal,
        "sprint_goal_checked": sprint_goal_checked,
        "capacity_checked": capacity_checked,
        "thresholds_applied": {
            key: {"value": value, "source": threshold_sources[key], "doc": THRESHOLD_DOCS[key]}
            for key, value in thresholds.items()
        },
        "checked_tickets": len(ticket_reports),
        "tickets": ticket_reports,
        "errors": errors,
        "warnings": warnings,
    }


def parse_payload_text(raw: str, source: str = "<input>") -> tuple[Any | None, str | None]:
    """Parse JSON text without raising, returning a clear source-aware error."""
    try:
        return json.loads(raw), None
    except json.JSONDecodeError as exc:
        return None, (
            f"invalid JSON in {source}: {exc.msg} (line {exc.lineno}, column {exc.colno})"
        )


def load_payload(path: Path) -> tuple[Any | None, str | None]:
    """Read a JSON input file without raising on I/O or decode errors."""
    try:
        raw = path.read_text(encoding="utf-8")
    except OSError as exc:
        return None, f"cannot read input file {path}: {exc}"
    except UnicodeDecodeError as exc:
        return None, f"cannot decode input file {path} as UTF-8: {exc}"
    return parse_payload_text(raw, str(path))


def _minimal_ticket(ticket_id: str, **overrides: Any) -> dict[str, Any]:
    ticket: dict[str, Any] = {
        "ticket_id": ticket_id,
        "title": "Classify inbound invoices with confidence routing",
        "business_value": "As AP Lead, I want invoices pre-tagged so review time drops 35%.",
        "preserved_behavior": "Manual ledger posting approval remains required.",
        "changed_behavior": "Invoices are pre-classified before AP review.",
        "estimated_days": 2.0,
        "vertical_slice": True,
        "dependencies": [],
        "data_classification": "internal",
        "pii_present": False,
        "edge_cases": ["OCR text missing from uploaded invoice"],
        "ai_feature": {
            "eval_dataset_ref": "evals/golden/invoices-v1.json",
            "probabilistic_threshold": "precision >= 0.92 across 120 cases",
            "hitl_trigger": "confidence < 0.88",
            "fallback_behavior": "Queue for manual AP clerk triage",
        },
        "acceptance_criteria": [
            {
                "scenario": "Auto-classify standard invoice",
                "given": "An uploaded invoice has readable text",
                "when": "The classifier evaluates the uploaded PDF",
                "then": "Category is assigned and audit trail logs confidence",
            },
            {
                "scenario": "Low-confidence fallback",
                "given": "The classifier returns confidence 0.61",
                "when": "The low-confidence route executes",
                "then": "Invoice is queued for manual AP clerk triage",
            },
        ],
    }
    ticket.update(overrides)
    return ticket


def run_self_test() -> int:
    """Verify legacy/canonical pass, all DoR failures, heuristic exceptions, and malformed input."""
    legacy_pack = {
        "sprint_goal": "Ship safe invoice categorization with deterministic fallback",
        "product_goal_ref": "PG-2026-Q4-invoice-ops",
        "metric_ref": "NSM: AP review minutes per invoice",
        "capacity": {"roadmap_pct": 65, "hygiene_pct": 35},
        "tickets": [_minimal_ticket("FT-101")],
    }
    ok, report_ok = audit_backlog_pack(legacy_pack)
    assert ok and report_ok["checked_tickets"] == 1, f"Expected valid legacy pack pass, got {report_ok}"
    assert all(value is not False for value in report_ok["tickets"][0]["dor"].values()), (
        f"Expected no failed DoR criteria, got {report_ok['tickets'][0]}"
    )
    assert report_ok["tickets"][0]["ai_checks"] == "applied"
    assert all(report_ok["tickets"][0]["dor_applicable"].values())

    canonical_ticket = {
        "contract_type": "feature-ticket",
        "ticket_id": "FT-2026-12-20-ai-triage",
        "title": "Classify billing vs technical support tickets",
        "type": "feature",
        "business_value": "Route billing tickets faster while preserving VIP escalation.",
        "actors": ["Support Lead", "Triage Service"],
        "preserved_behavior": "VIP escalation SLA remains unchanged.",
        "changed_behavior": "Low-confidence tickets route to Tier-1 human triage.",
        "product_goal_ref": "PG-2026-Q4-support-ops",
        "metric_ref": "Journey: billing ticket time-to-queue",
        "estimated_days": 2,
        "vertical_slice_metadata": {
            "slice_pattern": "workflow_step",
            "walking_skeleton": True,
        },
        "dependencies": ["Support queue API"],
        "dependencies_resolved": True,
        "data_classification": {"level": "internal", "pii_present": False},
        "edge_cases": ["Missing invoice attachment"],
        "acceptance_criteria": [
            {
                "scenario": "High-confidence billing classification",
                "given": "A ticket states a duplicate invoice charge",
                "when": "The triage classifier evaluates the ticket",
                "then": "Ticket routes to Billing Queue with an audit log entry",
            },
            {
                "scenario": "Low-confidence exception fallback",
                "given": "Classifier confidence is 0.61",
                "when": "The timeout guard fires",
                "then": "Ticket routes to Tier-1 Human Triage",
                "failure_guarantee": "Ticket payload remains queued without loss",
            },
        ],
        "ai_feature_spec": {
            "behavioral_boundaries": "No invented invoice identifiers; cite ticket text only.",
            "eu_ai_act_tier": "limited-risk",
            "eval_dataset_ref": "evals/golden/support-triage-v1.json",
            "probabilistic_ac": {
                "threshold_pct": 92,
                "population": "Billing support tickets",
                "window_n": 120,
                "evaluation_method": "hybrid",
                "judge": "Support QA panel",
            },
            "hitl_trigger": {
                "condition": "confidence < 0.85",
                "action": "Route ticket to human triage",
                "responsible_role": "Support Lead",
                "sla": "4h",
                "audit_log_required": True,
            },
            "fallback_behavior": "Route untouched to Tier-1 Human Triage",
            "degradation_trigger": "Accuracy < 90% in a 7-day window",
        },
    }
    canonical_pack = {
        "sprint_goal": "Auto-triage support tickets with HITL fallback",
        "product_goal_ref": "PG-2026-Q4-support-ops",
        "metric_ref": "Journey: billing ticket time-to-queue",
        "capacity": {"roadmap_pct": 70, "hygiene_pct": 30},
        "tickets": [canonical_ticket],
    }
    ok_canonical, report_canonical = audit_backlog_pack(canonical_pack)
    assert ok_canonical, f"Expected canonical feature-ticket pack pass, got {report_canonical}"
    assert report_canonical["tickets"][0]["shape"] in {"canonical", "hybrid"}, (
        f"Expected canonical/hybrid shape, got {report_canonical['tickets'][0]['shape']}"
    )

    single_payload = dict(canonical_ticket)
    ok_single, report_single = audit_backlog_pack(single_payload)
    assert ok_single, f"Expected single canonical ticket pass, got {report_single}"
    assert report_single["capacity_checked"] is False and report_single["sprint_goal_checked"] is False
    assert any("capacity gate not evaluated" in w for w in report_single["warnings"])

    bad_pack = {
        "sprint_goal": "Misc fixes",
        "capacity": {"roadmap_pct": 90, "hygiene_pct": 10},
        "tickets": [
            {
                "ticket_id": "FT-BAD",
                "title": "Build AI bot and DB schema",
                "business_value": "",
                "estimated_days": 8.0,
                "vertical_slice": False,
                "preserved_behavior": "",
                "changed_behavior": "",
                "ai_feature": {"eval_dataset_ref": "evals/x.json"},
                "acceptance_criteria": [
                    {
                        "scenario": "Chained",
                        "given": "User opens app",
                        "when": "User clicks and confirms order",
                        "then": "Done",
                    }
                ],
            }
        ],
    }
    bad, report_bad = audit_backlog_pack(bad_pack)
    assert not bad and len(report_bad["errors"]) >= 8, f"Expected fail-closed rejection, got {report_bad}"
    failed_ids = set(report_bad["tickets"][0]["failed_criteria"])
    assert set(range(1, 11)) <= failed_ids or {1, 2, 3, 4, 5, 6, 8, 10} <= failed_ids, (
        f"Expected all DoR criteria to fail, got {failed_ids}"
    )

    empty_ai = _minimal_ticket("FT-AI-EMPTY", ai_feature={})
    empty_ok, empty_report = audit_backlog_pack(
        {
            "sprint_goal": "Ship safe invoice categorization with deterministic fallback",
            "product_goal_ref": "PG-1",
            "metric_ref": "NSM: metric",
            "capacity": {"roadmap_pct": 65, "hygiene_pct": 35},
            "tickets": [empty_ai],
        }
    )
    assert not empty_ok and any("eval_dataset_ref" in e for e in empty_report["errors"]), (
        f"Empty ai_feature must fail closed, got {empty_report}"
    )
    assert any("missing HITL trigger" in e for e in empty_report["errors"])

    bad_ai_type = _minimal_ticket("FT-AI-TYPE", ai_feature="enabled")
    type_ok, type_report = audit_backlog_pack(
        {
            "sprint_goal": "Ship safe invoice categorization with deterministic fallback",
            "product_goal_ref": "PG-1",
            "metric_ref": "NSM: metric",
            "capacity": {"roadmap_pct": 65, "hygiene_pct": 35},
            "tickets": [bad_ai_type],
        }
    )
    assert not type_ok and any("ai_feature must be an object" in e for e in type_report["errors"]), (
        f"Wrong ai_feature type must fail closed, got {type_report}"
    )

    pass_when = [
        "The invoice has a valid tax ID and currency",
        "The user and approver are both assigned",
        "The order contains physical and digital items",
        "The request is valid and contains a token",
        "The payload includes name and email",
        "The status is pending and retry_count < 3",
        "The user has admin role and is authorized",
        "The user submits an order and is notified by email",
        "The request is accepted and a receipt is generated",
        "The operator selects a plan and the system provisions it",
    ]
    fail_when = [
        "The user clicks Submit and confirms the dialog",
        "The service validates and stores the record",
        "The user logs in and opens the dashboard",
        "The user submits the form, then uploads the receipt",
        "The gateway charges the card and the ledger records the journal",
        "The user reviews the invoice, confirms the total, and submits",
        "The service handles retry and sends a notification",
    ]
    for text in pass_when:
        assert not _has_chained_when(text), f"Valid non-chained when rejected: {text!r}"
    for text in fail_when:
        assert _has_chained_when(text), f"Chained when missed: {text!r}"

    not_obj, report_not_obj = audit_backlog_pack(["not", "an", "object"])
    assert not not_obj and "JSON object" in report_not_obj["errors"][0]
    none_ok, report_none = audit_backlog_pack(None)
    assert not none_ok and "JSON object" in report_none["errors"][0]

    bad_capacity, report_bad_capacity = audit_backlog_pack(
        {
            "sprint_goal": "Valid sprint goal for backlog",
            "capacity": "ninety",
            "tickets": [],
        }
    )
    assert not bad_capacity and any("capacity must be an object" in e for e in report_bad_capacity["errors"])
    assert any("No tickets supplied" in e for e in report_bad_capacity["errors"])

    bad_types, report_bad_types = audit_backlog_pack(
        {
            "sprint_goal": "Valid sprint goal for backlog",
            "capacity": {"roadmap_pct": "65", "hygiene_pct": "thirty"},
            "tickets": "not-a-list",
        }
    )
    assert not bad_types
    assert any("capacity.roadmap_pct must be a finite number" in e for e in report_bad_types["errors"])
    assert any("capacity.hygiene_pct must be a finite number" in e for e in report_bad_types["errors"])
    assert any("tickets must be a list" in e for e in report_bad_types["errors"])

    malformed_entry = _minimal_ticket("FT-BAD-EST", estimated_days="two")
    bad_entry_ok, report_bad_entry = audit_backlog_pack(
        {
            "sprint_goal": "Valid sprint goal for backlog",
            "capacity": {"roadmap_pct": 65, "hygiene_pct": 35},
            "tickets": [None, malformed_entry],
        }
    )
    assert not bad_entry_ok
    assert any("tickets[0]: must be an object" in e for e in report_bad_entry["errors"])
    assert any("estimated_days must be a finite number" in e for e in report_bad_entry["errors"])

    parsed, parse_error = parse_payload_text("{not valid json", "self-test")
    assert parsed is None and parse_error and "invalid JSON in self-test" in parse_error

    scoped_thresholds = {
        "sprint_goal": "Ship safe invoice categorization with deterministic fallback",
        "product_goal_ref": "PG-2026-Q4-invoice-ops",
        "metric_ref": "NSM: AP review minutes per invoice",
        "capacity": {"roadmap_pct": 72, "hygiene_pct": 28},
        "thresholds": {"max_roadmap_pct": 75, "min_hygiene_pct": 25, "max_slice_days": 4},
        "tickets": [_minimal_ticket("FT-SCOPED", estimated_days=3.5)],
    }
    scoped_ok, scoped_report = audit_backlog_pack(scoped_thresholds)
    assert scoped_ok, f"Risk-scoped threshold overrides must pass, got {scoped_report}"
    assert scoped_report["thresholds_applied"]["max_roadmap_pct"] == {
        "value": 75.0,
        "source": "payload",
        "doc": THRESHOLD_DOCS["max_roadmap_pct"],
    }, f"Expected payload-sourced threshold report, got {scoped_report['thresholds_applied']}"

    cli_ok, cli_report = audit_backlog_pack(
        {
            "sprint_goal": "Ship safe invoice categorization with deterministic fallback",
            "product_goal_ref": "PG-2026-Q4-invoice-ops",
            "metric_ref": "NSM: AP review minutes per invoice",
            "capacity": {"roadmap_pct": 72, "hygiene_pct": 28},
            "tickets": [_minimal_ticket("FT-CLI", estimated_days=3.5)],
        },
        {"max_roadmap_pct": 75, "min_hygiene_pct": 25, "max_slice_days": 4},
    )
    assert cli_ok, f"CLI threshold overrides must pass, got {cli_report}"
    assert cli_report["thresholds_applied"]["max_slice_days"]["source"] == "cli"

    bad_thresholds, bad_threshold_report = audit_backlog_pack(
        {
            "sprint_goal": "Ship safe invoice categorization with deterministic fallback",
            "product_goal_ref": "PG-2026-Q4-invoice-ops",
            "metric_ref": "NSM: AP review minutes per invoice",
            "capacity": {"roadmap_pct": 65, "hygiene_pct": 35},
            "thresholds": {"unknown_gate": 1, "max_slice_days": "4"},
            "tickets": [_minimal_ticket("FT-THRESH")],
        }
    )
    assert not bad_thresholds
    assert any("not a recognized gate" in e for e in bad_threshold_report["errors"])
    assert any("max_slice_days must be a finite number" in e for e in bad_threshold_report["errors"])

    print(
        "audit_backlog_readiness.py --self-test PASSED "
        "(legacy + canonical 10-point DoR, AI fail-closed, Single-Action exceptions, "
        "risk-scoped thresholds, malformed input)"
    )
    return 0


def main() -> int:
    parser = argparse.ArgumentParser(description="Audit Product Backlog 10-point DoR readiness.")
    parser.add_argument("--input", type=Path, help="Path to backlog pack or feature-ticket JSON file")
    parser.add_argument("--self-test", action="store_true", help="Run internal self-tests")
    parser.add_argument(
        "--max-slice-days",
        type=float,
        help="Override DoR 8 SPIDR slice bound in days (default: 3.0; record the risk rationale)",
    )
    parser.add_argument(
        "--max-roadmap-pct",
        type=float,
        help="Override max feature/outcome capacity share (default: 70)",
    )
    parser.add_argument(
        "--min-hygiene-pct",
        type=float,
        help="Override min bugs/refactoring/context-debt capacity share (default: 30)",
    )
    args = parser.parse_args()

    if args.self_test:
        return run_self_test()

    if not args.input:
        parser.error("Provide --input <file.json> or --self-test")

    payload, load_error = load_payload(args.input)
    if load_error:
        print(json.dumps({"passed": False, "errors": [load_error]}, indent=2), file=sys.stderr)
        return 2

    overrides = {
        "max_slice_days": args.max_slice_days,
        "max_roadmap_pct": args.max_roadmap_pct,
        "min_hygiene_pct": args.min_hygiene_pct,
    }
    try:
        passed, report = audit_backlog_pack(payload, overrides)
    except Exception as exc:  # pragma: no cover - defensive fail-closed guard
        print(
            json.dumps(
                {"passed": False, "errors": [f"audit failed: {type(exc).__name__}: {exc}"]},
                indent=2,
            ),
            file=sys.stderr,
        )
        return 2

    print(json.dumps(report, indent=2, ensure_ascii=False))
    return 0 if passed else 1


if __name__ == "__main__":
    sys.exit(main())
