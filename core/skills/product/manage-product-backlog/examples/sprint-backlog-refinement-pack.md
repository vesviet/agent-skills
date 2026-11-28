# Worked Example: Sprint 14 Backlog Refinement & Probabilistic AI Acceptance

## 1. Sprint Goal & Capacity Envelope
- **Product Goal**: Cut manual support ticket routing time by 40% while maintaining `< 0.5%` misrouted billing escalations.
- **Sprint 14 Goal**: *"Auto-triage inbound billing vs technical tickets with confidence-gated HITL fallback and deterministic audit logging."*
- **Capacity Split (70/30 Rule)**: `65%` Sprint Goal feature slices | `35%` bug fixes + Golden Eval curation + `AGENTS.md` context hygiene.

## 2. Machine Audit Input (`backlog.json`)
```json
{
  "sprint_goal": "Auto-triage inbound billing vs technical tickets with HITL fallback",
  "capacity": {
    "roadmap_pct": 65,
    "hygiene_pct": 35
  },
  "tickets": [
    {
      "ticket_id": "FT-1401",
      "title": "Classify billing vs technical support tickets with HITL low-confidence routing",
      "business_value": "As a Support Lead, I want tickets classified automatically with safe low-confidence escalation so that urgent billing outages never sit in generic queues.",
      "estimated_days": 2.0,
      "vertical_slice": true,
      "preserved_behavior": "Manual escalation SLA timer and VIP customer priority tags remain unchanged.",
      "ai_feature": {
        "eval_dataset_ref": "evals/golden/support-triage-v1.json",
        "min_cases": 120,
        "probabilistic_threshold": "precision >= 0.92, recall >= 0.88 over 120 golden cases",
        "hitl_trigger": "confidence < 0.85 OR billing_dispute_amount_usd > 500",
        "fallback_behavior": "Route ticket untouched to Tier-1 human triage queue with warning badge"
      },
      "acceptance_criteria": [
        {
          "scenario": "High-confidence billing classification",
          "given": "An inbound ticket states a duplicate invoice charge with confidence >= 0.85",
          "when": "The triage classifier evaluates the ticket",
          "then": "The ticket routes to Billing Queue and records model_version + confidence audit log"
        },
        {
          "scenario": "Graceful degradation on low confidence or model timeout",
          "given": "Classifier returns confidence 0.61 or exceeds 2000ms SLA",
          "when": "The triage timeout guard fires",
          "then": "The ticket routes deterministically to Tier-1 Human Triage with zero lost payload"
        }
      ]
    }
  ]
}
```

## 3. Audit Output & Sprint Review Outcome
- Running `python3 scripts/audit_backlog_readiness.py --input backlog.json` verifies DoR completeness (`10/10`), single-action `when`, AI probabilistic threshold + HITL + fallback presence, and `roadmap_pct <= 70`.
- At Sprint Review, QA reports `precision = 0.94`, `recall = 0.90`, `hallucination = 0.4%`, `mutation_score = 81%`, and `0` regressions on VIP priority tags → **Increment Accepted**; 7 ambiguous production edge cases added to `support-triage-v1.json`.
