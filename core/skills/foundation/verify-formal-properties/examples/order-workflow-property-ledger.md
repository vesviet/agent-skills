# Worked Example: Order Lifecycle 6-Property Proof & Ledger

## 1. Domain Block: Pure Order Transitions (`order_workflow.py`)

Assumptions documented alongside every run:
- Whole integer currency units (`total = 3`, payments `{0, 1, 2, 3, 4}`).
- Single-order execution without concurrent actors.
- Terminal states: `delivered` OR (`cancelled` and `refunded == paid`).

```python
# Invariant examples enforced across all reachable states:
# 1) 0 <= state["paid"] <= state["total"]
# 2) 0 <= state["refunded"] <= state["paid"]
# 3) state["status"] == "paid" => state["paid"] == state["total"]
```

## 2. Planted-Bug Red Proof (`verify/red/order-conservation.txt`)

Before trusting the passing run, inject a subtle bug (e.g., allowing `refund()` twice without checking `refunded >= paid`) and record the counterexample log:

```text
FAIL invariant[refund_bounded]: violated at step=4 trace=[pay(2), cancel, refund, refund]
  state={"total": 3, "status": "cancelled", "paid": 2, "refunded": 4}
```

## 3. Corresponding `verify/ledger.tsv` Entries

```tsv
id	kind	property	covers	covers_hash	command	level	red	status	checked_at	commit	ran_hash
order-conservation	invariant	Paid never exceeds total and refunded never exceeds paid across all reachable states	src/order_workflow.py	9f4c21a0b7e12d34	python verify/check_order.py	exhaustive	verify/red/order-conservation.txt	holds	2026-11-29T10:00:00Z	a1b2c3d	9f4c21a0b7e12d34
order-payment-seam	system_seam	Order payment postcondition paid==total satisfies fulfillment ship() precondition	src/order_workflow.py,src/fulfillment.py	3c8d1122a4e5901b	python verify/check_seam.py	exhaustive	verify/red/order-payment-seam.txt	holds	2026-11-29T10:02:00Z	a1b2c3d	3c8d1122a4e5901b
landing-hero-copy	waived	Static CSS layout and marketing copy carry no state transitions	src/ui/hero.css	-	-	waived	-	waived	2026-11-29T10:03:00Z	a1b2c3d	-
```

## 4. Audit Verification Output

```bash
python core/skills/foundation/verify-formal-properties/scripts/verify_property_ledger.py audit-ledger verify/ledger.tsv --repo-root .
# -> AUDIT PASSED: 3 rows checked (holds=2, waived=1, blocked=0)
```
