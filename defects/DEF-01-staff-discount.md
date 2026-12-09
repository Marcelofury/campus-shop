# DEF-01: STAFF customers receive 5% discount instead of 15%

| Field | Value |
|-------|-------|
| ID | DEF-01 |
| Rule | R2 (customer-type discount) |
| Component | `src/campusshop/pricing.py` - `DISCOUNT_RATES` |
| Status | Open (reported, not fixed) |
| Severity | High |
| Priority | High |

## Environment

CampusShop (Flask) at commit `bd8bf3c`; Windows; Python 3.14.3; pytest 9.2.0;
in-process Flask test client; in-memory inventory (`AAA` = 10.00).

## Steps to reproduce

1. Send `POST /orders` with header `X-Customer-Id: alice` and body:

   ```json
   {"customer_type": "STAFF", "items": [{"sku": "AAA", "quantity": 9}]}
   ```

2. Read `pricing.customer_discount` from the 201 response.

Automated:

```
.venv\Scripts\python.exe -m pytest "tests/blackbox/test_decision_table_r2r3r4.py::test_decision_table_pricing[DT-R3-staff-none]" --runxfail -q
```

## Expected result

Subtotal 90.00; STAFF discount 15% = **13.50**; shipping 0.00 (STAFF); total
**76.50**.

## Actual result

Subtotal 90.00; STAFF discount 5% = **4.50**; shipping 0.00; total **85.50**.

## Evidence

The strict-xfail test fails when run with `--runxfail`:

```
>       assert pricing["customer_discount"] == customer_discount
E       assert 4.5 == 13.5
```

The same rate error appears in `DT-R6-staff-welcome5`, `DT-R9-staff-bulk20-below`
and `DT-R12-staff-bulk20-above`.

## Exposing test

`tests/blackbox/test_decision_table_r2r3r4.py::test_decision_table_pricing[DT-R3-staff-none]`
(marked `xfail(strict=True)` with reason "DEF-01").

## Severity justification

**High.** Every STAFF order is overcharged by 10% of the subtotal. This is a
systematic, customer-facing billing error that damages trust and requires
manual refunds.

## Priority justification

**High.** It affects an entire customer segment on every order, is trivial to
fix (one value), and shipping is already a known rule, so leaving it blocks a
correct release.

## Suggested fix

Change `"STAFF": 0.05` to `"STAFF": 0.15` in `DISCOUNT_RATES` (not applied; the
defect is retained for the examination).
