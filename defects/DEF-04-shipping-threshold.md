# DEF-04: Free shipping is not applied at a subtotal of exactly 100.00

| Field | Value |
|-------|-------|
| ID | DEF-04 |
| Rule | R4 (shipping threshold) |
| Component | `src/campusshop/pricing.py` - `calculate_total` |
| Status | Open (reported, not fixed) |
| Severity | Low |
| Priority | High |

## Environment

CampusShop (Flask) at commit `bd8bf3c`; Windows; Python 3.14.3; pytest 9.2.0;
in-process Flask test client; in-memory inventory (`AAA` = 10.00).

## Steps to reproduce

1. Send `POST /orders` with header `X-Customer-Id: alice` and body:

   ```json
   {"customer_type": "GUEST", "items": [{"sku": "AAA", "quantity": 10}]}
   ```

2. Read `pricing.shipping`.

Automated:

```
.venv\Scripts\python.exe -m pytest "tests/blackbox/test_decision_table_r2r3r4.py::test_bva_shipping_threshold_exact_100_is_free" --runxfail -q
```

## Expected result

Shipping is free at **100.00 or more**, so at subtotal 100.00 shipping is
**0.00** and total **100.00**.

## Actual result

The code uses `running > 100.00`, so shipping is **7.50** and total
**107.50**.

## Evidence

```
>       assert pricing["shipping"] == 0.00
E       assert 7.5 == 0.0
```

## Exposing test

`tests/blackbox/test_decision_table_r2r3r4.py::test_bva_shipping_threshold_exact_100_is_free`
(marked `xfail(strict=True)` for DEF-04).

## Severity justification

**Low.** The financial impact is one shipping fee of 7.50, only at the exact
boundary, with no data loss or security consequence.

## Priority justification

**High.** This is the required low-severity/high-priority case: 100.00 is the
most common free-shipping target, the error is visible to every customer at
checkout, it directly harms perceived fairness, and it is a one-character fix
that should not wait.

## Suggested fix

Use `running >= 100.00`. Not applied; defect retained.
