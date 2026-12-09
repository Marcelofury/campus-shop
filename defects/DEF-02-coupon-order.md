# DEF-02: Coupon is applied before the customer discount

| Field | Value |
|-------|-------|
| ID | DEF-02 |
| Rule | R2/R4 (discount and coupon ordering) |
| Component | `src/campusshop/pricing.py` - `calculate_total` |
| Status | Open (reported, not fixed) |
| Severity | Medium |
| Priority | Medium |

## Environment

CampusShop (Flask) at commit `bd8bf3c`; Windows; Python 3.14.3; pytest 9.2.0;
in-process Flask test client; in-memory inventory (`AAA` = 10.00).

## Steps to reproduce

1. Send `POST /orders` with header `X-Customer-Id: alice` and body:

   ```json
   {"customer_type": "STUDENT",
    "items": [{"sku": "AAA", "quantity": 9}],
    "coupon": "WELCOME5"}
   ```

2. Read `pricing.customer_discount` and `pricing.total`.

Automated:

```
.venv\Scripts\python.exe -m pytest "tests/blackbox/test_decision_table_r2r3r4.py::test_decision_table_pricing[DT-R5-student-welcome5]" --runxfail -q
```

## Expected result

The customer discount is computed on the subtotal and the coupon is applied
afterwards (R2 then R4): student 10% of 90.00 = **9.00**, coupon 5.00, shipping
7.50, total **83.50**.

## Actual result

The coupon is subtracted first (90.00 - 5.00 = 85.00), then the student
discount is 10% of 85.00 = **8.50**, shipping 7.50, total **84.00**.

## Evidence

```
>       assert pricing["customer_discount"] == customer_discount
E       assert 8.5 == 9.0
```

For `DT-R11-student-bulk20-above` the same ordering error gives
`assert 20.0 == 25.0`.

## Exposing test

`tests/blackbox/test_decision_table_r2r3r4.py::test_decision_table_pricing[DT-R5-student-welcome5]`
(and `[DT-R11-student-bulk20-above]`), marked `xfail(strict=True)` for DEF-02.

## Severity justification

**Medium.** Incorrect ordering changes the discount base for every order that
combines a customer discount with a coupon. The monetary error per order is
small, but it is systematic and violates two pricing rules.

## Priority justification

**Medium.** It does not lose money in a single dramatic way, but it must be
corrected with the pricing engine rewrite because it affects many orders and is
visible on receipts.

## Suggested fix

Apply the customer discount first, then the coupon (swap the two blocks and use
the post-discount running total for `BULK20`). Not applied; defect retained.
