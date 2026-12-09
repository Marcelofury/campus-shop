# DEF-03: BULK20 rejects an order whose subtotal is exactly 200.00

| Field | Value |
|-------|-------|
| ID | DEF-03 |
| Rule | R4 (BULK20 coupon) |
| Component | `src/campusshop/pricing.py` - `calculate_total` |
| Status | Open (reported, not fixed) |
| Severity | Low |
| Priority | Medium |

## Environment

CampusShop (Flask) at commit `bd8bf3c`; Windows; Python 3.14.3; pytest 9.2.0;
in-process Flask test client; in-memory inventory (`AAA` = 10.00).

## Steps to reproduce

1. Send `POST /orders` with header `X-Customer-Id: alice` and body:

   ```json
   {"customer_type": "GUEST",
    "items": [{"sku": "AAA", "quantity": 20}],
    "coupon": "BULK20"}
   ```

2. Read `pricing.coupon_discount`.

Automated:

```
.venv\Scripts\python.exe -m pytest "tests/blackbox/test_decision_table_r2r3r4.py::test_bva_bulk20_threshold_exact_200_is_eligible" --runxfail -q
```

## Expected result

The specification says BULK20 applies to orders of **200.00 or more**, so at
subtotal 200.00 the coupon discount is 20% = **40.00** and total **160.00**.

## Actual result

The code uses `subtotal > 200.00`, so the coupon is **0.00** and total
**200.00**.

## Evidence

```
>       assert pricing["coupon_discount"] == 40.00
E       assert 0.0 == 40.0
```

## Exposing test

`tests/blackbox/test_decision_table_r2r3r4.py::test_bva_bulk20_threshold_exact_200_is_eligible`
(marked `xfail(strict=True)` for DEF-03).

## Severity justification

**Low.** Only the exact boundary value 200.00 is affected; the customer loses
one 20% discount in a narrow case, with no data corruption or security impact.

## Priority justification

**Medium.** The 200.00 threshold is a natural cart total, so the boundary is
likely to be hit, and the fix is a one-character change. It is more urgent than
its severity suggests but below payment/refund defects.

## Suggested fix

Use `subtotal >= 200.00`. Not applied; defect retained.
