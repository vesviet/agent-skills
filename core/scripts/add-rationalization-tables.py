#!/usr/bin/env python3
"""Add Common Rationalizations and Red Flags tables to all skills.

Scans all SKILL.md files, detects if tables exist, and generates skill-specific
rationalizations/red-flags from templates based on skill category.
Preserves existing content.
"""

from __future__ import annotations

import argparse
import re
import sys
from pathlib import Path
from typing import Any

# Ensure core/scripts is in sys.path
sys.path.insert(0, str(Path(__file__).resolve().parent))

from common import ROOT, collect_skill_files, parse_frontmatter

# Templates by category
RATIONALIZATION_TEMPLATES = {
    "agent": {
        "rationalizations": [
            ("\"I'll delegate without checking scope\"", "Delegation without scope validation violates toolbox lock and boundary lock."),
            ("\"The worker can infer context from my full chat history\"", "Workers receive zero assumed context; every task must be self-contained."),
            ("\"Re-dispatch the reviewer immediately after the fix\"", "Confirm fix report includes covering tests, exact command, and raw exit-code-0 output first."),
            ("\"Kill the worker now to clean up; I'll grab its diff later\"", "Merge or cherry-pick edits from share/branch workspaces and verify on root before calling kill."),
            ("\"Let me pause and ask the user if I should run task 2\"", "Continue executing the approved plan; log minor calls as Ruling and stop only on 4 hard stop conditions."),
        ],
        "red_flags": [
            "Delegating prohibited skills outside role toolbox",
            "Skipping contract validation on returned artifacts",
            "Assuming worker has prior conversation context",
            "Accepting failed delegations without retry/escalation",
            "Not tracking token usage and model for cost observability",
        ],
    },
    "backend": {
        "rationalizations": [
            ("\"API contract can be implicit\"", "Implicit contracts cause drift; all interfaces must be validated and frozen (OpenAPI 3.1/JSON Schema/Protobuf)."),
            ("\"I'll write the tests after the implementation\"", "Red tests must exist in sandbox before green implementation (Gate 2)."),
            ("\"Database schema changes don't need migration scripts\"", "Expand-Contract pattern requires 3 phases: Expand → Migrate → Contract."),
            ("\"This endpoint is simple, no auth needed\"", "All endpoints require auth boundary validation per action-boundaries.yaml."),
            ("\"Performance optimization can wait\"", "Blast radius and regression risk matrix must be evaluated per slice."),
        ],
        "red_flags": [
            "No boundary validation on API endpoints",
            "Skipping auth/authorization checks",
            "Implicit API contracts without schema validation",
            "Missing migration scripts for schema changes",
            "No blast radius assessment for shared module changes",
        ],
    },
    "frontend": {
        "rationalizations": [
            ("\"Visual polish is optional\"", "Accessibility (WCAG 2.2 AA) and Core Web Vitals (INP < 200ms) are mandatory quality gates."),
            ("\"I'll add a11y attributes later\"", "ARIA, keyboard navigation, and screen reader support must be built-in from slice 1."),
            ("\"State management doesn't need testing\"", "Frontend state coverage required: unit, integration, and visual regression tests."),
            ("\"Responsive design works on my screen\"", "Test at 320px, 768px, 1440px viewports; APCA contrast, focus rings verified."),
            ("\"Bundle size doesn't matter for this feature\"", "Performance budgets enforced per slice; feature flags enable progressive rollout."),
        ],
        "red_flags": [
            "Missing accessibility attributes (ARIA, keyboard, screen reader)",
            "No state coverage in tests",
            "Untested responsive breakpoints",
            "Ignoring Core Web Vitals budgets",
            "No feature flags for user-visible slices",
        ],
    },
    "security-data": {
        "rationalizations": [
            ("\"Security review later\"", "Threat model and OWASP ASI/ASVS checks required before any implementation slice."),
            ("\"This data isn't sensitive\"", "All data classified per data-classification.yaml; PII/secrets never in logs."),
            ("\"Supply chain scan is optional\"", "OWASP AST02 supply chain guard required; SBOM reachability analysis mandatory."),
            ("\"I'll rotate secrets after deploy\"", "Secrets managed via ExternalSecrets/ESO; no hardcoded values ever."),
            ("\"Red team exercise can wait\"", "AI red-teaming (prompt injection, model extraction) in pressure evals."),
        ],
        "red_flags": [
            "No threat model for new features",
            "Secrets or PII in code/logs",
            "Skipping supply chain scans",
            "No OWASP ASI/ASVS validation",
            "Missing red-team pressure scenarios",
        ],
    },
    "gamedev": {
        "rationalizations": [
            ("\"Determinism doesn't matter\"", "Fixed timestep, deterministic simulation, and frame-allocation budgets are mandatory."),
            ("\"I'll optimize performance later\"", "Profile-game-performance required per slice; WebGL/three.js budgets enforced."),
            ("\"Physics can be approximate\"", "Collision/physics configuration validated; ECS systems architectured for determinism."),
            ("\"Save/load is an afterthought\"", "Implement-save-persistence required before gameplay systems integration."),
            ("\"Audio mixing doesn't need tuning\"", "Dynamic game audio mixing validated across platforms."),
        ],
        "red_flags": [
            "Non-fixed timestep in game loop",
            "Frame allocations without budgets",
            "Non-deterministic simulation state",
            "Missing save/load persistence",
            "Unprofiled WebGL/shader performance",
        ],
    },
    "platform": {
        "rationalizations": [
            ("\"Deploy first, monitor later\"", "Liveness/readiness probes, resource limits, and rollback plans required pre-deploy."),
            ("\"Observability is optional\"", "Structured logging, RED/USE metrics, and distributed tracing mandatory."),
            ("\"CI/CD can be manual\"", "Automated pipeline with sandbox tiers (Tier 1-3) per execution-sandbox.md."),
            ("\"Secrets in config maps are fine\"", "ExternalSecrets/ESO required; no plaintext secrets in GitOps."),
            ("\"Rollback plan can be improvised\"", "Feature flag kill-switch and ISO 8601 cleanup target per slice."),
        ],
        "red_flags": [
            "Missing liveness/readiness probes",
            "No resource requests/limits",
            "Plaintext secrets in manifests",
            "No automated rollback procedure",
            "Missing observability stack (logs/metrics/traces)",
        ],
    },
    "mmo": {
        "rationalizations": [
            ("\"Compliance is optional\"", "REVIEW-SYSTEM LOCK and audit tracking mandatory for all MMO operations."),
            ("\"Proxy fleet doesn't need monitoring\"", "Deploy-proxyware-fleet requires health checks and scaling policies."),
            ("\"Asset tracking is manual\"", "Manage-mmo-assets with automated inventory and drift detection."),
            ("\"Campaign ROI can be estimated\"", "Analyze-campaign-roi with attributed tracking and fraud detection."),
            ("\"Automation scripts don't need review\"", "Create-automation-script with REVIEW-SYSTEM LOCK enforcement."),
        ],
        "red_flags": [
            "No REVIEW-SYSTEM LOCK enforcement",
            "Missing proxy fleet health checks",
            "Manual asset tracking processes",
            "Unattributed campaign ROI",
            "Unreviewed automation scripts",
        ],
    },
    "foundation": {
        "rationalizations": [
            ("\"This is simple, I don't need a spec\"", "Simple tasks don't need long specs, but they still need acceptance criteria."),
            ("\"I'll write the spec after I code it\"", "That's documentation, not specification. The spec's value is forcing clarity before code."),
            ("\"Planning is overhead\"", "Spec-driven development prevents rework; thin vertical slices deliver value faster."),
            ("\"I can skip the verification checklist\"", "Verification checklists are mandatory gates, not optional suggestions."),
            ("\"Good enough to ship without tests\"", "Mutation score ≥75% and blast radius verification required per Gate 4."),
        ],
        "red_flags": [
            "Starting code without written requirements",
            "Asking \"should I just start building?\" before clarifying done",
            "Skipping verification checklists",
            "Point estimates without uncertainty bounds (P10/P50/P90)",
            "No acceptance criteria for deliverables",
        ],
    },
    "documentation": {
        "rationalizations": [
            ("\"Documentation can be generated later\"", "Documentation deltas must be listed in delivery plan; writer role owns downstream."),
            ("\"LLMs.txt is optional\"", "Configure-llms-txt required for AI-consumable documentation surfaces."),
            ("\"Tech radar doesn't need updates\"", "Write-tech-radar tracks technology decisions; stale radar causes drift."),
        ],
        "red_flags": [
            "Missing documentation_deltas in delivery plan",
            "No LLMs.txt configuration",
            "Stale technology radar",
            "No structured documentation frameworks",
        ],
    },
    "content": {
        "rationalizations": [
            ("\"SEO is just keywords\"", "Technical SEO audit, schema markup, and content optimization are distinct skills."),
            ("\"Content audit is optional\"", "Audit-content required before repurposing; SEO optimization validated."),
        ],
        "red_flags": [
            "No technical SEO audit before publishing",
            "Missing schema markup implementation",
            "Content repurposed without audit",
            "No keyword/intent validation",
        ],
    },
    "commerce": {
        "rationalizations": [
            ("\"Payment integration is simple\"", "Integrate-payment-gateway requires PCI DSS scope, webhook validation, idempotency."),
            ("\"Checkout flow doesn't need testing\"", "Handle-checkout-flow with full test coverage including edge cases."),
        ],
        "red_flags": [
            "Missing PCI DSS compliance checks",
            "No webhook signature validation",
            "Missing idempotency keys",
            "Untested checkout edge cases",
        ],
    },
    "repo-ops": {
        "rationalizations": [
            ("\"Code review is a formality\"", "Review-code requires evidence-based findings; review-service for service-level."),
            ("\"Commit messages don't matter\"", "Commit-code with conventional commits; navigate-service for context."),
        ],
        "red_flags": [
            "Rubber-stamp code reviews",
            "Non-conventional commit messages",
            "Missing service navigation context",
            "No troubleshooting runbooks",
        ],
    },
    "product": {
        "rationalizations": [
            ("\"Roadmap prioritization is intuitive\"", "Prioritize-roadmap with evidence, RICE/WSJF, and story mapping."),
            ("\"Product discovery can be skipped\"", "Conduct-product-discovery required before build-story-map."),
        ],
        "red_flags": [
            "No evidence-based prioritization",
            "Skipping product discovery",
            "No story mapping before delivery",
            "Missing SaaS metrics modeling",
        ],
    },
    "meetings-analysis": {
        "rationalizations": [
            ("\"Meeting notes are sufficient\"", "Analyze-business-requirements extracts structured requirements; meeting-review for decisions."),
        ],
        "red_flags": [
            "No structured requirement extraction",
            "Decisions not tracked from meetings",
            "Data analysis without business context",
        ],
    },
    "education": {
        "rationalizations": [
            ("\"Learning plan doesn't need structure\"", "Design-learning-plan with objectives, assessments, and exercises."),
        ],
        "red_flags": [
            "No learning objectives defined",
            "Missing assessment criteria",
            "Exercises not aligned to objectives",
        ],
    },
    "legal-compliance": {
        "rationalizations": [
            ("\"Legal review can wait\"", "Draft-legal-opinion and audit-ai-compliance required before ship."),
            ("\"Vietnam legal is niche\"", "Manage-vietnam-legal for jurisdiction-specific compliance."),
        ],
        "red_flags": [
            "No legal opinion for new features",
            "Missing AI compliance audit",
            "Jurisdiction gaps in compliance",
        ],
    },
    "ai-agent": {
        "rationalizations": [
            ("\"Agent evaluation is optional\"", "Agent-evaluation with golden benchmarks and blind bakeoff required."),
            ("\"Context optimization is premature\"", "Context-optimization and memory-hygiene prevent token bloat."),
        ],
        "red_flags": [
            "No agent evaluation benchmarks",
            "Unbounded context growth",
            "Memory compaction not configured",
        ],
    },
    "ai": {
        "rationalizations": [
            ("\"Model routing is automatic\"", "Agent-model-routing with explicit tier selection and cost tracking."),
            ("\"vLLM deploy is set-and-forget\"", "Deploy-vllm-inference requires probes, scaling, and GPU optimization."),
        ],
        "red_flags": [
            "No model routing configuration",
            "Missing vLLM health probes",
            "No GPU utilization optimization",
        ],
    },
    "mobile": {
        "rationalizations": [
            ("\"Mobile deploy is same as web\"", "Deploy-mobile-app requires code signing, store compliance, OTA strategy."),
            ("\"Cross-platform means no testing\"", "Develop-mobile-app with platform-specific test matrices."),
        ],
        "red_flags": [
            "Missing code signing setup",
            "No app store compliance check",
            "Platform-specific bugs untested",
        ],
    },
    "seo": {
        "rationalizations": [
            ("\"Schema markup is optional\"", "Implement-schema-markup required for rich results; audit-technical-seo validates."),
        ],
        "red_flags": [
            "No schema markup on key pages",
            "Technical SEO audit skipped",
            "Core Web Vitals not monitored",
        ],
    },
}

# Default fallback
DEFAULT_TEMPLATE = {
    "rationalizations": [
        ("\"This is simple, I don't need a spec\"", "Simple tasks don't need long specs, but they still need acceptance criteria."),
        ("\"I'll write the spec after I code it\"", "That's documentation, not specification. The spec's value is forcing clarity before code."),
    ],
    "red_flags": [
        "Starting to write code without any written requirements",
        "Asking \"should I just start building?\" before clarifying what \"done\" means",
    ],
}


def get_skill_category(skill_path: Path) -> str:
    """Extract category from skill path (e.g., core/skills/backend/... -> backend)."""
    parts = skill_path.parts
    try:
        skills_idx = parts.index("skills")
        if skills_idx + 1 < len(parts):
            return parts[skills_idx + 1]
    except ValueError:
        pass
    return "foundation"


def get_skill_name(skill_path: Path) -> str:
    """Extract skill name from path."""
    return skill_path.parent.name


def has_rationalization_table(body: str) -> bool:
    """Check if skill already has Common Rationalizations table."""
    return bool(re.search(r"(?m)^## Common Rationalizations\b", body))


def has_red_flags_section(body: str) -> bool:
    """Check if skill already has Red Flags section (any format)."""
    return bool(re.search(r"(?m)^## Red Flags\b", body))


def generate_rationalization_section(category: str, skill_name: str) -> str:
    """Generate Common Rationalizations markdown table."""
    template = RATIONALIZATION_TEMPLATES.get(category, DEFAULT_TEMPLATE)
    lines = ["## Common Rationalizations", "", "| Rationalization | Reality |", "|---|---|"]
    for rat, reality in template["rationalizations"]:
        lines.append(f"| {rat} | {reality} |")
    return "\n".join(lines)


def generate_red_flags_section(category: str, skill_name: str) -> str:
    """Generate Red Flags markdown list."""
    template = RATIONALIZATION_TEMPLATES.get(category, DEFAULT_TEMPLATE)
    lines = ["## Red Flags", ""]
    for flag in template["red_flags"]:
        lines.append(f"- {flag}")
    return "\n".join(lines)


def insert_sections(body: str, *sections: str) -> str:
    """Insert the new sections before Failure Modes or at end of file."""
    # Find insertion point: before ## Failure Modes, or before ## Security Guardrails, or at end
    failure_modes_idx = body.find("\n## Failure Modes")
    security_idx = body.find("\n## Security Guardrails")
    
    insert_idx = -1
    if failure_modes_idx != -1:
        insert_idx = failure_modes_idx
    elif security_idx != -1:
        insert_idx = security_idx
    else:
        insert_idx = len(body)
    
    # Ensure we have proper newlines
    if insert_idx > 0 and body[insert_idx - 1] != "\n":
        insert_idx = body.rfind("\n", 0, insert_idx) + 1
    
    new_sections = "\n" + "\n\n".join(sections) + "\n"
    return body[:insert_idx] + new_sections + body[insert_idx:]


def process_skill(skill_path: Path, dry_run: bool = False) -> tuple[bool, str]:
    """Process a single skill file. Returns (changed, message)."""
    content = skill_path.read_text(encoding="utf-8")
    meta, body, _ = parse_frontmatter(content)
    
    category = get_skill_category(skill_path)
    skill_name = get_skill_name(skill_path)
    
    has_rational = has_rationalization_table(body)
    has_red = has_red_flags_section(body)
    
    if has_rational and has_red:
        return False, f"{skill_path.relative_to(ROOT)}: already has both sections"
    
    sections_to_add = []
    if not has_rational:
        sections_to_add.append(generate_rationalization_section(category, skill_name))
    if not has_red:
        sections_to_add.append(generate_red_flags_section(category, skill_name))
    
    new_body = insert_sections(body, *sections_to_add)
    
    # Reconstruct frontmatter
    fm_lines = ["---"]
    for k, v in meta.items():
        if isinstance(v, list):
            fm_lines.append(f"{k}: {v}")
        else:
            fm_lines.append(f"{k}: {v}")
    fm_lines.append("---")
    new_content = "\n".join(fm_lines) + "\n" + new_body
    
    if not dry_run:
        skill_path.write_text(new_content, encoding="utf-8")
        return True, f"{skill_path.relative_to(ROOT)}: added rationalization tables (category: {category})"
    else:
        return True, f"[DRY RUN] {skill_path.relative_to(ROOT)}: would add tables (category: {category})"


def main() -> int:
    parser = argparse.ArgumentParser(description="Add Common Rationalizations and Red Flags to all skills.")
    parser.add_argument("--dry-run", action="store_true", help="Show what would be changed without writing")
    parser.add_argument("--category", help="Process only skills in specific category")
    args = parser.parse_args()
    
    skill_files = collect_skill_files()
    
    if args.category:
        skill_files = [f for f in skill_files if get_skill_category(f) == args.category]
    
    changed = 0
    skipped = 0
    
    for skill_path in skill_files:
        try:
            was_changed, msg = process_skill(skill_path, dry_run=args.dry_run)
            if was_changed:
                changed += 1
                print(msg)
            else:
                skipped += 1
        except Exception as exc:
            print(f"ERROR processing {skill_path}: {exc}", file=sys.stderr)
    
    print(f"\nSummary: {changed} skills updated, {skipped} skills already had tables")
    return 0


if __name__ == "__main__":
    sys.exit(main())