# Worked Example: AI B2B Checkout Quote Assistant Discovery

## 1. Desired Outcome & Framing
- **Desired Outcome**: Increase self-serve B2B bulk quote-to-order conversion from `18%` to `>= 26%` within Q1 without expanding manual sales-ops headcount.
- **Triangulated Signals**:
  - Telemetry: `44%` cart abandonment occurs on bulk tier-pricing/tax-exemption step.
  - Support queue: `310` tickets/month asking sales ops *"which freight tier & VAT exemption rule applies to 50+ units?"*

## 2. Opportunity Solution Tree (Top Branch)
- **Opportunity**: Buyers abandon bulk checkouts because freight + tier-discount rules feel opaque before invoicing.
- **Three Candidate Solutions**:
  1. Static interactive tier/freight calculator table on cart page.
  2. Conversational AI Quote Assistant answering tier/freight/VAT questions and drafting formal quotes.
  3. Instant Sales-Ops Slack callback SLA button.

## 3. Scored Assumption Register (`assumptions.json`)
```json
{
  "initiative": "b2b-checkout-quote-assistant",
  "kill_criteria": [
    "Kill AI assistant if prototype usability < 80% unassisted completion across 6 buyers",
    "Kill AI path if model hallucination rate on VAT/discount quotes exceeds 0.5% on 30 real historical RFQs"
  ],
  "assumptions": [
    {
      "id": "ASM-01",
      "risk_type": "value",
      "statement": "Buyers abandon bulk checkouts due to pricing/VAT opacity rather than budget freeze",
      "impact": 5,
      "confidence": 4,
      "validation_experiment": "Exit-poll + checkout funnel segmentation on 50+ unit carts",
      "status": "validated"
    },
    {
      "id": "ASM-02",
      "risk_type": "feasibility",
      "statement": "LLM + deterministic pricing engine hits >= 99.5% arithmetic & policy accuracy on real RFQs",
      "impact": 5,
      "confidence": 2,
      "validation_experiment": "30-case model interview comparing pure LLM vs deterministic pricing tool-use",
      "status": "pending"
    }
  ]
}
```
Notice `ASM-02` scores `5 * (6 - 2) = 20 >= 15`: engineering build MUST NOT start until the 30-case model interview proves deterministic pricing tool-use solves arithmetic errors!

## 4. Model Interview Result & Discovery Pivot
- Pure LLM quoting failed arithmetic/VAT rules on `6/30` cases (hallucination `20% > 0.5%` kill trigger!).
- **Pivot before sprint build**: AI handles **intent extraction & RFQ parsing only**; a deterministic Go pricing microservice computes all discounts, freight, and VAT totals (`0%` arithmetic hallucination). Re-scored `ASM-02` confidence to `4` (`risk_score = 10`), passing gate cleanly.
- Hand off validated scope to `contracts/schemas/solution-brief.json` and `manage-product-backlog`.
