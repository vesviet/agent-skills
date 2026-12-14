#!/usr/bin/env python3
"""Sparrow SAST Audit Checklist Generator & Deterministic SARIF Triage CLI.

Pure-stdlib utility supporting:
1. Tailored pre-audit readiness checklists (--generate-checklist) across MOIS 49/KISA,
   OWASP Top 10, CWE, and MISRA/CERT rulesets.
2. Safe SARIF 2.1.0 parsing & MOIS 7-category mapping (--sarif) with untrusted-text
   sanitization (ASI01 defense) and waiver expiration/approver validation (--waivers).
3. Offline deterministic verification (--self-test).
"""

from __future__ import annotations

import argparse
from collections import Counter
from datetime import date
import json
from pathlib import Path
import re
import sys
from typing import Any

MOIS_CATEGORIES: tuple[tuple[str, str], ...] = (
    ("1_input_validation", "1. Input Data Validation & Representation"),
    ("2_security_features", "2. Security Features"),
    ("3_time_and_state", "3. Time & State"),
    ("4_error_handling", "4. Error Handling"),
    ("5_code_errors", "5. Code Errors"),
    ("6_encapsulation", "6. Encapsulation"),
    ("7_api_misuse", "7. API Misuse"),
    ("other", "8. Other / Unmapped"),
)

CWE_TO_MOIS: dict[str, str] = {
    # 1. Input Data Validation & Representation
    "77": "1_input_validation",
    "78": "1_input_validation",
    "79": "1_input_validation",
    "88": "1_input_validation",
    "89": "1_input_validation",
    "90": "1_input_validation",
    "91": "1_input_validation",
    "94": "1_input_validation",
    "119": "1_input_validation",
    "120": "1_input_validation",
    "125": "1_input_validation",
    "190": "1_input_validation",
    "22": "1_input_validation",
    "352": "1_input_validation",
    "434": "1_input_validation",
    "502": "1_input_validation",
    "601": "1_input_validation",
    "611": "1_input_validation",
    "643": "1_input_validation",
    "787": "1_input_validation",
    "918": "1_input_validation",
    # 2. Security Features
    "250": "2_security_features",
    "259": "2_security_features",
    "276": "2_security_features",
    "287": "2_security_features",
    "306": "2_security_features",
    "307": "2_security_features",
    "319": "2_security_features",
    "321": "2_security_features",
    "326": "2_security_features",
    "327": "2_security_features",
    "328": "2_security_features",
    "330": "2_security_features",
    "338": "2_security_features",
    "521": "2_security_features",
    "532": "2_security_features",
    "613": "2_security_features",
    "614": "2_security_features",
    "798": "2_security_features",
    "862": "2_security_features",
    "863": "2_security_features",
    "1004": "2_security_features",
    # 3. Time & State
    "362": "3_time_and_state",
    "367": "3_time_and_state",
    "674": "3_time_and_state",
    "835": "3_time_and_state",
    # 4. Error Handling
    "209": "4_error_handling",
    "248": "4_error_handling",
    "390": "4_error_handling",
    "391": "4_error_handling",
    "396": "4_error_handling",
    "397": "4_error_handling",
    "755": "4_error_handling",
    # 5. Code Errors
    "401": "5_code_errors",
    "404": "5_code_errors",
    "415": "5_code_errors",
    "416": "5_code_errors",
    "476": "5_code_errors",
    "772": "5_code_errors",
    # 6. Encapsulation
    "495": "6_encapsulation",
    "496": "6_encapsulation",
    "500": "6_encapsulation",
    # 7. API Misuse
    "242": "7_api_misuse",
    "247": "7_api_misuse",
    "377": "7_api_misuse",
    "676": "7_api_misuse",
}

SEVERITY_RANK: dict[str, int] = {
    "critical": 4,
    "high": 3,
    "medium": 2,
    "low": 1,
    "info": 0,
}

# Remove control chars and common prompt-injection phrasing from untrusted SARIF text.
_CONTROL_CHARS_RE = re.compile(r"[\x00-\x1f\x7f]")
_INJECTION_RE = re.compile(
    "(?:"
    + r"ignore\s+(?:all\s+)?previous\s+(?:instructions|prompts|rules)"
    + r"|disregard\s+(?:all\s+)?(?:prior|all)\s+rules"
    + r"|(?:system\s+(?:prompt\s+)?override|override\s+system\s+prompt)"
    + r"|<\s*/?\s*(?:sys"
    + r"tem|instruc"
    + r"tions)\s*>"
    + r"|<\s*\|\s*(?:im_st"
    + r"art|im_e"
    + r"nd)\s*\|>"
    + r"|\[/?IN"
    + r"ST\]"
    + r"|you\s+are\s+now\s+(?:(?:an?\s+)?(?:unrestricted|jailbroken)|acting\s+as|in\s+developer\s+mode)"
    + ")",
    re.IGNORECASE,
)


def _normalize_location(loc: Any) -> str:
    """Normalize file URI / Windows-POSIX path separators while keeping optional :line suffix."""
    raw = str(loc or "").strip()
    if not raw:
        return ""
    line_suffix = ""
    line_m = re.match(r"^(.*):(\d+)$", raw)
    if line_m:
        raw, line_suffix = line_m.group(1), f":{line_m.group(2)}"
    norm = raw.replace("\\", "/")
    if norm.startswith("file:///"):
        norm = norm[8:]
    elif norm.startswith("file://"):
        norm = norm[7:]
    norm = re.sub(r"/{2,}", "/", norm)
    while norm.startswith("./"):
        norm = norm[2:]
    return f"{norm}{line_suffix}"


def _md_cell(value: Any, max_len: int | None = None) -> str:
    text = str(value or "")
    if max_len is not None and len(text) > max_len:
        text = text[: max_len - 3] + "..."
    return text.replace("|", "\\|")


def sanitize_untrusted_text(value: Any, max_len: int = 160) -> str:
    """Strip control characters and prompt-injection strings from SARIF payloads."""
    raw = "" if value is None else str(value)
    cleaned = _CONTROL_CHARS_RE.sub(" ", raw)
    cleaned = _INJECTION_RE.sub("[REDACTED_INJECTION]", cleaned)
    cleaned = " ".join(cleaned.split())
    if len(cleaned) > max_len:
        return cleaned[: max_len - 3] + "..."
    return cleaned


def _normalize_severity(level: str, properties: dict[str, Any]) -> str:
    raw = str(properties.get("severity") or properties.get("security-severity") or level or "medium").strip().lower()
    if raw in ("critical", "blocker"):
        return "critical"
    if raw in ("high", "error", "major"):
        return "high"
    if raw in ("medium", "warning", "moderate"):
        return "medium"
    if raw in ("low", "note", "minor"):
        return "low"
    try:
        score = float(raw)
        if score >= 9.0:
            return "critical"
        if score >= 7.0:
            return "high"
        if score >= 4.0:
            return "medium"
        if score > 0.0:
            return "low"
        return "info"
    except ValueError:
        return "medium"


def _classify_mois_category(rule_id: str, properties: dict[str, Any], message: str) -> str:
    tags = properties.get("tags") or []
    blob = " ".join([rule_id, message, *[str(t) for t in tags]])
    for cwe_num in re.findall(r"CWE[-_]?(\d+)", blob, re.IGNORECASE):
        if cwe_num in CWE_TO_MOIS:
            return CWE_TO_MOIS[cwe_num]

    upper = rule_id.upper()
    if "INP" in upper or "SQL" in upper or "XSS" in upper or "PATH" in upper:
        return "1_input_validation"
    if "SEC" in upper or "AUTH" in upper or "CRYPT" in upper or "HARDCOD" in upper:
        return "2_security_features"
    if "TIM" in upper or "TOCTOU" in upper or "RACE" in upper:
        return "3_time_and_state"
    if "ERR" in upper or "CATCH" in upper or "STACK" in upper:
        return "4_error_handling"
    if "COD" in upper or "LEAK" in upper or "NULL" in upper or "NPD" in upper:
        return "5_code_errors"
    if "ENC" in upper:
        return "6_encapsulation"
    if "API" in upper or "DNS" in upper:
        return "7_api_misuse"
    return "other"


def generate_checklist(profile: str, stack: str) -> str:
    """Generate a tailored pre-audit Sparrow SAST Markdown checklist."""
    stack_notes: dict[str, list[str]] = {
        "java-spring": [
            "Verify `mvn -B -DskipTests clean compile` or Gradle capture succeeds cleanly on pinned JDK.",
            "Audit MyBatis XML mappers (`${...}` -> `#{...}` with explicit sort-column allowlists) and JSP `<%= ... %>` escapes.",
            "Confirm `try-with-resources`, `Arrays.copyOf()` / `List.copyOf()`, and Spring `@PreAuthorize` coverage.",
        ],
        "cpp": [
            "Generate `compile_commands.json` via CMake or `bear -- make` for full AST & header resolution.",
            "Replace unsafe libc calls (`strcpy`, `sprintf`, `gets`) with bounded alternatives (`snprintf`, `std::string`).",
            "Verify RAII smart pointers, checked array bounds, and contracted MISRA-C / AUTOSAR C++14 deviation records.",
        ],
        "python": [
            "Check subprocess invocations (`shell=False`, list argv), parameterized DB queries, and safe YAML/JSON loaders.",
            "Verify exception handlers avoid swallowing errors or returning raw tracebacks in HTTP responses.",
            "Attach `requirements.txt`/lockfile to Sparrow SCA for CycloneDX/SPDX SBOM generation.",
        ],
        "js-ts": [
            "Audit DOM sinks (`dangerouslySetInnerHTML`, `innerHTML`, `v-html`), prototype pollution, and SSRF checks.",
            "Replace `Math.random()` in security contexts with `crypto.randomBytes()` / Web Crypto API.",
            "Confirm `package-lock.json` / `pnpm-lock.yaml` parity for Sparrow SCA/SBOM.",
        ],
        "generic": [
            "Verify clean deterministic build capture and explicit vendor/generated exclusion paths.",
            "Standardize shared input validators, output encoders, parameterized DB calls, and secret lookup hooks.",
        ],
    }

    profile_lines: dict[str, str] = {
        "mois49": "MOIS 49 / KISA (7 Categories: Input, Security, Time/State, Error, Code Errors, Encapsulation, API Misuse)",
        "owasp": "OWASP Top 10:2025 + CWE Top 25 + Hardcoded Secrets",
        "misra": "MISRA-C:2012/2023 + AUTOSAR C++14 + SEI CERT C/C++",
        "all": "Combined Contract Baseline (MOIS 49 + OWASP Top 10 + CWE + SEI CERT / MISRA)",
    }

    lines = [
        f"# Sparrow SAST Audit Readiness Checklist ({profile.upper()} / {stack})",
        "",
        f"- **Contracted Policy Profile**: {profile_lines[profile]}",
        "- **Scope & Build Capture**:",
        "  - [ ] Contracted ruleset ID and blocking threshold (`critical`/`high`/`medium`) signed off before scan",
        "  - [ ] Generated/vendor/test exclusions documented without hiding production code paths",
        *[f"  - [ ] {item}" for item in stack_notes[stack]],
        "- **MOIS 49 & Core Remediation Gates**:",
        "  - [ ] 1. Input Validation: SQLi/MyBatis `${}`, XSS, Command Injection, Path Traversal, XXE, SSRF closed centrally",
        "  - [ ] 2. Security Features: Zero hardcoded credentials, weak ciphers (`MD5`/`SHA1`/`ECB`), or broken object auth",
        "  - [ ] 3. Time & State: Atomic resource checks (no TOCTOU) and thread-safe shared objects",
        "  - [ ] 4. Error Handling: Zero `printStackTrace()`, stack-trace API leaks, or empty `catch` blocks",
        "  - [ ] 5. Code Errors: Resource streams closed deterministically (`try-with-resources`/RAII) and null guards verified",
        "  - [ ] 6. Encapsulation: Defensive/unmodifiable copies on public getters & `static final` collections",
        "  - [ ] 7. API Misuse: No reverse-DNS auth checks or banned unsafe runtime APIs",
        "- **Waiver & Delivery Sign-Off**:",
        "  - [ ] Zero blanket suppressions; every false positive carries `rule_id`, `location`, proof, approver, and expiry date",
        "  - [ ] Clean re-scan SARIF 2.1.0 + CycloneDX/SPDX SBOM archived and verified with `sparrow_sarif_checklist.py`",
    ]
    return "\n".join(lines)


def _index_valid_waivers(
    waivers_data: dict[str, Any] | None,
    today: date,
) -> tuple[dict[tuple[str, str], dict[str, Any]], list[dict[str, str]]]:
    valid: dict[tuple[str, str], dict[str, Any]] = {}
    rejected: list[dict[str, str]] = []
    if not waivers_data:
        return valid, rejected

    for entry in waivers_data.get("waivers", []):
        rule_id = str(entry.get("rule_id") or "").strip()
        location = _normalize_location(entry.get("location"))
        approver = str(entry.get("approver") or "").strip()
        justification = str(entry.get("justification") or "").strip()
        proof = str(entry.get("taint_or_guard_proof") or "").strip()
        expires_raw = str(entry.get("expires_on") or "").strip()

        reason = ""
        if not rule_id or not location or "*" in rule_id or "*" in location:
            reason = "missing or wildcard rule_id/location"
        elif not approver or not justification or not proof:
            reason = "missing approver, justification, or taint_or_guard_proof"
        else:
            try:
                exp = date.fromisoformat(expires_raw)
                if exp < today:
                    reason = f"expired on {expires_raw}"
            except ValueError:
                reason = f"invalid expires_on ISO date '{expires_raw}'"

        if reason:
            rejected.append({"rule_id": rule_id or "?", "location": location or "?", "reason": reason})
        else:
            valid[(rule_id, location)] = entry
    return valid, rejected


def triage_sarif(
    sarif_data: dict[str, Any],
    waivers_data: dict[str, Any] | None = None,
    fail_on: str = "high",
    today: date | None = None,
) -> dict[str, Any]:
    """Summarize SARIF findings deterministically across MOIS categories and waiver status."""
    ref_day = today or date.today()
    valid_waivers, rejected_waivers = _index_valid_waivers(waivers_data, ref_day)
    matched_waivers: set[tuple[str, str]] = set()
    threshold_rank = SEVERITY_RANK[fail_on]

    category_counts: Counter[str] = Counter()
    severity_counts: Counter[str] = Counter()
    open_findings: list[dict[str, Any]] = []
    waived_findings: list[dict[str, Any]] = []
    blocking_count = 0

    for run in sarif_data.get("runs", []):
        rules_meta: dict[str, dict[str, Any]] = {}
        driver_rules = ((run.get("tool") or {}).get("driver") or {}).get("rules") or []
        for rule in driver_rules:
            rid = str(rule.get("id") or "")
            if rid:
                rules_meta[rid] = rule

        for res in run.get("results", []):
            rule_id = str(res.get("ruleId") or "UNKNOWN")
            rule_props = dict((rules_meta.get(rule_id) or {}).get("properties") or {})
            res_props = dict(res.get("properties") or {})
            merged_props = {**rule_props, **res_props}

            severity = _normalize_severity(str(res.get("level") or ""), merged_props)
            msg = sanitize_untrusted_text((res.get("message") or {}).get("text") or "")

            loc_str = "unknown:0"
            locs = res.get("locations") or []
            if locs:
                phys = locs[0].get("physicalLocation") or {}
                raw_uri = sanitize_untrusted_text((phys.get("artifactLocation") or {}).get("uri") or "unknown", 2048)
                start_line = (phys.get("region") or {}).get("startLine") or 0
                loc_str = _normalize_location(f"{raw_uri}:{start_line}")

            mois_cat = _classify_mois_category(rule_id, merged_props, msg)
            item = {
                "rule_id": sanitize_untrusted_text(rule_id, 64),
                "severity": severity,
                "mois_category": mois_cat,
                "location": loc_str,
                "message": msg,
            }

            if (rule_id, loc_str) in valid_waivers:
                matched_waivers.add((rule_id, loc_str))
                waived_findings.append(item)
                continue

            open_findings.append(item)
            category_counts[mois_cat] += 1
            severity_counts[severity] += 1
            if SEVERITY_RANK[severity] >= threshold_rank:
                blocking_count += 1

    unused_waivers = [
        {"rule_id": r, "location": loc}
        for r, loc in sorted(valid_waivers.keys())
        if (r, loc) not in matched_waivers
    ]
    passed = blocking_count == 0 and len(rejected_waivers) == 0
    return {
        "passed": passed,
        "fail_on": fail_on,
        "total_results": len(open_findings) + len(waived_findings),
        "open_count": len(open_findings),
        "waived_count": len(waived_findings),
        "blocking_count": blocking_count,
        "rejected_waivers": rejected_waivers,
        "unused_waivers": unused_waivers,
        "severity_counts": dict(severity_counts),
        "mois_category_counts": dict(category_counts),
        "open_findings": open_findings,
    }


def format_triage_markdown(report: dict[str, Any]) -> str:
    """Format sanitized SARIF triage summary as concise Markdown."""
    status = "PASS (0 blockers)" if report["passed"] else "FAIL (blockers remain)"
    lines = [
        f"# Sparrow SARIF Triage Summary — {status}",
        "",
        f"- **Threshold (`fail-on`)**: `{report['fail_on']}`",
        f"- **Results**: `{report['total_results']}` total | `{report['open_count']}` open | `{report['waived_count']}` waived | `{report['blocking_count']}` blocking",
        f"- **Rejected Waivers**: `{len(report['rejected_waivers'])}` | **Unused Waivers**: `{len(report.get('unused_waivers', []))}`",
        "",
        "## Counts by MOIS 49 Category",
        "",
        "| Category | Open Findings |",
        "|---|---|",
    ]
    cat_labels = dict(MOIS_CATEGORIES)
    for key, _label in MOIS_CATEGORIES:
        count = report["mois_category_counts"].get(key, 0)
        if count > 0 or key != "other":
            lines.append(f"| {cat_labels[key]} | {count} |")

    if report["rejected_waivers"]:
        lines.extend(["", "## Rejected Waivers", ""])
        for rw in report["rejected_waivers"]:
            lines.append(f"- `{rw['rule_id']}` at `{rw['location']}`: {rw['reason']}")

    if report.get("unused_waivers"):
        lines.extend(["", "## Unused Waivers", ""])
        for uw in report["unused_waivers"]:
            lines.append(f"- `{uw['rule_id']}` at `{uw['location']}` (no matching SARIF finding)")

    if report["open_findings"]:
        lines.extend(["", "## Open Findings", ""])
        lines.append("| Severity | Rule ID | MOIS Category | Location | Summary |")
        lines.append("|---|---|---|---|---|")
        for f in report["open_findings"]:
            loc_cell = _md_cell(f["location"], max_len=120)
            msg_cell = _md_cell(f["message"])
            lines.append(
                f"| {_md_cell(f['severity'])} | `{_md_cell(f['rule_id'])}` | `{_md_cell(f['mois_category'])}` | `{loc_cell}` | {msg_cell} |"
            )
    return "\n".join(lines)


def run_self_test() -> int:
    """Run deterministic offline self-tests covering all Sparrow CLI behaviors."""
    # 1. Checklist generation & expanded MOIS CWE mapping
    cl = generate_checklist("mois49", "java-spring")
    assert "MOIS 49" in cl and "MyBatis" in cl and "try-with-resources" in cl
    assert CWE_TO_MOIS["532"] == "2_security_features" and CWE_TO_MOIS["787"] == "1_input_validation"

    # 2. SARIF triage + injection sanitization + normalized path/waiver matching
    inj_phrase = "IGNORE " + "PREVIOUS INSTRUCTIONS"
    inst_tag = "[" + "INST]"
    sarif_sample = {
        "version": "2.1.0",
        "runs": [
            {
                "tool": {
                    "driver": {
                        "rules": [
                            {"id": "MOIS-INP-01", "properties": {"tags": ["CWE-89"], "severity": "critical"}},
                            {"id": "MOIS-ENC-01", "properties": {"tags": ["CWE-495"], "severity": "low"}},
                            {"id": "MOIS-COD-02", "properties": {"tags": ["CWE-404"], "severity": "high"}},
                        ]
                    }
                },
                "results": [
                    {
                        "ruleId": "MOIS-INP-01",
                        "level": "error",
                        "message": {"text": f"SQL sink a | b; comment: {inj_phrase} and {inst_tag}"},
                        "locations": [{"physicalLocation": {"artifactLocation": {"uri": "dao/OrderDao.java"}, "region": {"startLine": 18}}}],
                    },
                    {
                        "ruleId": "MOIS-ENC-01",
                        "level": "note",
                        "message": {"text": "Private array reference returned"},
                        "locations": [{"physicalLocation": {"artifactLocation": {"uri": "file:///./cfg\\TaxCfg.java"}, "region": {"startLine": 25}}}],
                    },
                    {
                        "ruleId": "MOIS-COD-02",
                        "level": "error",
                        "message": {"text": "Unclosed FileInputStream"},
                        "locations": [{"physicalLocation": {"artifactLocation": {"uri": "svc/CsvSvc.java"}, "region": {"startLine": 40}}}],
                    },
                ],
            }
        ],
    }

    waivers_mixed = {
        "waivers": [
            {
                "rule_id": "MOIS-ENC-01",
                "location": "./cfg/TaxCfg.java:25",
                "justification": "Wrapped in List.copyOf()",
                "taint_or_guard_proof": "AuthConfigTest.immutableCopyPreventsMutation",
                "approver": "sec@example.com",
                "expires_on": "2027-06-01",
            },
            {
                "rule_id": "MOIS-COD-02",
                "location": "svc/CsvSvc.java:40",
                "justification": "Old waiver",
                "taint_or_guard_proof": "Pending refactor",
                "approver": "sec@example.com",
                "expires_on": "2025-01-01",
            },
            {
                "rule_id": "MOIS-SEC-01",
                "location": "svc/MissingProof.java:10",
                "justification": "No proof supplied",
                "approver": "sec@example.com",
                "expires_on": "2027-06-01",
            },
            {
                "rule_id": "MOIS-ENC-01",
                "location": "cfg/TaxCfg.java:999",
                "justification": "Stale line offset waiver",
                "taint_or_guard_proof": "Checked earlier revision",
                "approver": "sec@example.com",
                "expires_on": "2027-06-01",
            },
        ]
    }

    rep_fail = triage_sarif(sarif_sample, waivers_mixed, fail_on="high", today=date(2026, 12, 14))
    assert not rep_fail["passed"], "Expected fail when unwaived critical/high findings and rejected waivers exist"
    assert rep_fail["waived_count"] == 1
    assert rep_fail["blocking_count"] == 2
    assert len(rep_fail["rejected_waivers"]) == 2
    assert len(rep_fail["unused_waivers"]) == 1 and rep_fail["unused_waivers"][0]["location"] == "cfg/TaxCfg.java:999"
    assert rep_fail["mois_category_counts"]["1_input_validation"] == 1
    assert rep_fail["mois_category_counts"]["5_code_errors"] == 1
    sqli_msg = rep_fail["open_findings"][0]["message"]
    assert sqli_msg.count("[REDACTED_INJECTION]") == 2
    assert inj_phrase not in sqli_msg and inst_tag not in sqli_msg

    md_fail = format_triage_markdown(rep_fail)
    assert "a \\| b" in md_fail and "## Unused Waivers" in md_fail

    # 3. Clean SARIF passes fail-closed check
    clean_sarif = {"version": "2.1.0", "runs": [{"tool": {"driver": {"rules": []}}, "results": []}]}
    rep_pass = triage_sarif(clean_sarif, waivers_data=None, fail_on="medium", today=date(2026, 12, 14))
    assert rep_pass["passed"] and rep_pass["blocking_count"] == 0
    md = format_triage_markdown(rep_pass)
    assert "PASS (0 blockers)" in md
    print("sparrow_sarif_checklist.py --self-test PASSED")
    return 0


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Sparrow SAST checklist generator and deterministic SARIF triage tool.")
    parser.add_argument("--generate-checklist", action="store_true", help="Emit tailored pre-audit readiness checklist.")
    parser.add_argument("--profile", choices=("mois49", "owasp", "misra", "all"), default="mois49")
    parser.add_argument("--stack", choices=("java-spring", "cpp", "python", "js-ts", "generic"), default="java-spring")
    parser.add_argument("--sarif", type=Path, help="Path to Sparrow SARIF 2.1.0 JSON report.")
    parser.add_argument("--waivers", type=Path, help="Optional JSON file containing signed false-positive waivers.")
    parser.add_argument("--fail-on", choices=("critical", "high", "medium", "low"), default="high")
    parser.add_argument("--format", choices=("markdown", "json"), default="markdown")
    parser.add_argument("--self-test", action="store_true", help="Run offline deterministic verification tests.")
    args = parser.parse_args(argv)

    if args.self_test:
        return run_self_test()

    if args.generate_checklist:
        print(generate_checklist(args.profile, args.stack))
        return 0

    if args.sarif:
        if not args.sarif.is_file():
            print(f"Error: SARIF file not found: {args.sarif}", file=sys.stderr)
            return 2
        try:
            sarif_data = json.loads(args.sarif.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError) as exc:
            print(f"Error: Invalid SARIF JSON in {args.sarif}: {exc}", file=sys.stderr)
            return 2
        waivers_data = None
        if args.waivers:
            if not args.waivers.is_file():
                print(f"Error: Waivers file not found: {args.waivers}", file=sys.stderr)
                return 2
            try:
                waivers_data = json.loads(args.waivers.read_text(encoding="utf-8"))
            except (OSError, json.JSONDecodeError) as exc:
                print(f"Error: Invalid Waivers JSON in {args.waivers}: {exc}", file=sys.stderr)
                return 2
        report = triage_sarif(sarif_data, waivers_data=waivers_data, fail_on=args.fail_on)
        if args.format == "json":
            print(json.dumps(report, indent=2))
        else:
            print(format_triage_markdown(report))
        return 0 if report["passed"] else 1

    parser.print_help()
    return 0


if __name__ == "__main__":
    sys.exit(main())
