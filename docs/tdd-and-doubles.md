# Task 4: Test Doubles and TDD with R7

## 1. Test doubles for `OrderService.pay`

`pay` (`src/campusshop/service.py`) depends on the inventory and payment gateway.
The tests in `tests/unit/test_order_service_doubles.py` isolate it with three
distinct double types; the definitions are in `tests/unit/doubles.py`.

| Double | Type | Where used | Justification |
|--------|------|------------|---------------|
| `StubInventory` | **Stub** | Out-of-stock tests | Only needs to *feed* a stock level (0); no interaction or state change is of interest, so canned answers keep the test deterministic. |
| `FakeInventory` | **Fake** (also spies) | Successful pay / declined pay | A small working in-memory catalogue lets us assert the *state* after pay (stock 200 → 198) and spy on `reduce_stock` calls without the real gateway latency. |
| `Mock(spec=PaymentGateway)` | **Mock** | All pay/cancel tests | Payment correctness is an *interaction*: verify `charge` was called once with `(order.id, order.pricing.total)` and that `refund` is called with the payment reference and amount. |

Tests and results:

| Test | Expectation | Result |
|------|-------------|--------|
| `pay_charges_once_with_correct_amount` | single `charge` with exact amount | PASS |
| `pay_reduces_stock_for_each_item` | stock reduced, spy records call | PASS |
| `pay_out_of_stock_does_not_charge` | `OutOfStockError`, no charge | PASS |
| `pay_declined_payment_leaves_order_created` | `PaymentDeclined`, stock unchanged | PASS |
| `cancel_paid_order_calls_refund` | `refund` called once | **XFAIL** – seeded defect DEF-R5: `cancel` never calls `refund` |
| `pay_single_out_of_stock_item_is_rejected` | `OutOfStockError` for qty 1 | **XFAIL** – seeded defect DEF-R6: stock check skipped when `quantity == 1` |

Both defect tests are marked `xfail(strict=True)` with the defect ID as the reason:
the verification is still executed (and fails as expected), the suite stays green
for the CI quality gate, and a later fix turns them into `XPASS` failures so the
markers are removed. Defects are reported, not fixed.

## 2. TDD: R7 loyalty discount

**Requirement:** a STUDENT customer whose ID ends with `@stud.campus.edu` and
whose order contains 5 or more items gets an extra 2% loyalty discount after the
student discount but before coupons.

**Assumptions (documented because the rule text is ambiguous):**

- "5 or more items" = **sum of line quantities** (total units), not line count;
  a boundary test covers exactly 5 and a three-line 2+2+1 case.
- "additional 2%" = 2% of the **post-student** amount (multiplicative;
  effective 11.8% off the subtotal), not 2% of the raw subtotal.
- ID matching is case-sensitive and uses `endswith`, so `…@stud.campus.edu.evil`
  is rejected.

**Formula on the new path:**
`student = subtotal × 0.10` → `loyalty = (subtotal − student) × 0.02` → coupon
(`WELCOME5` flat 5.00, or `BULK20` 20% when subtotal ≥ 200) → shipping.

Worked evidence (asserted in `tests/unit/test_loyalty_r7.py`):

| Case | Expected total |
|------|----------------|
| STUDENT, `@stud…`, 10 units of 10.00 | 95.70 |
| Same with `BULK20` (25 units, subtotal 250) | 176.40 |
| Same with `WELCOME5` | 90.70 |
| STUDENT, non-`@stud` ID, 10 units (no loyalty) | 97.50 |
| Three lines 2+2+1 units (5 total) | 51.60 |

**TDD commit history** (`git log --oneline`):

1. `RED: add failing R7 loyalty discount tests` – 12 failures, one control test passing.
2. `GREEN: implement R7 loyalty discount` – added `src/campusshop/loyalty.py`,
   `PricingCalculator.calculate_total_with_loyalty`, and the routing branch in
   `OrderService.create_order`; all 17 tests pass, 2 known defects xfailed.
3. `REFACTOR: tidy R7 loyalty discount` – the rate is now sourced through
   `LoyaltyDiscount.amount` so eligibility and amount share one constant;
   behaviour unchanged.

Only additive R7 code was introduced. The pre-existing pricing path and its
seeded defects (coupon ordering, staff rate, strict thresholds) are untouched
for orders that are not loyalty-eligible.
