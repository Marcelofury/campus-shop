# DEF-06: A quantity of 50 is rejected although R1 allows it

| Field | Value |
|-------|-------|
| ID | DEF-06 |
| Rule | R1 (quantity per line) |
| Component | `src/campusshop/service.py` - `_validate_item` |
| Status | Open (reported, not fixed) |
| Severity | Medium |
| Priority | Low |

## Environment

CampusShop (Flask) at commit `bd8bf3c`; Windows; Python 3.14.3; pytest 9.2.0;
in-process Flask test client; in-memory inventory (`AAA` = 10.00).

## Steps to reproduce

1. Send `POST /orders` with header `X-Customer-Id: alice` and body:

   ```json
   {"customer_type": "GUEST", "items": [{"sku": "AAA", "quantity": 50}]}
   ```

Automated:

```
.venv\Scripts\python.exe -m pytest "tests/blackbox/test_ep_bva_r1_quantity.py::test_bva_quantity_boundaries[BVA-qty-50-valid-upper]" --runxfail -q
```

## Expected result

R1 allows 1 to **50** units per line, so quantity 50 is valid: **HTTP 201**.

## Actual result

The validation uses `1 <= qty < 50`, so quantity 50 is rejected:
**HTTP 400**.

## Evidence

```
>       assert post_order(client, single_item(quantity)).status_code == expected
E       AssertionError: assert 400 == 201
```

## Exposing test

`tests/blackbox/test_ep_bva_r1_quantity.py::test_bva_quantity_boundaries[BVA-qty-50-valid-upper]`
(marked `xfail(strict=True)` for DEF-06).

## Severity justification

**Medium.** A legitimate upper-boundary order is refused, causing lost sales.
There is no data corruption; the customer can work around it by splitting the
line.

## Priority justification

**Low.** Only the exact value 50 is affected, a split into 49 + 1 is a working
workaround, and it does not involve money leaving the system, so it can follow
the payment and pricing defects.

## Suggested fix

Use `1 <= qty <= 50`. Not applied; defect retained.
