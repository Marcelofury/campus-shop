# DEF-05: WELCOME5 can be reused by the same customer

| Field | Value |
|-------|-------|
| ID | DEF-05 |
| Rule | R3 (WELCOME5 is once per customer) |
| Component | `src/campusshop/service.py` - `create_order` |
| Status | Open (reported, not fixed) |
| Severity | High |
| Priority | Medium |

## Environment

CampusShop (Flask) at commit `bd8bf3c`; Windows; Python 3.14.3; pytest 9.2.0;
in-process Flask test client; `CouponRepository` in memory (has `has_used`).

## Steps to reproduce

1. As `X-Customer-Id: alice`, POST `/orders` with body
   `{"customer_type": "GUEST", "items": [{"sku": "AAA", "quantity": 2}], "coupon": "WELCOME5"}`
   - returns 201.
2. Repeat the exact same request for the same customer.

Automated:

```
.venv\Scripts\python.exe -m pytest "tests/blackbox/test_decision_table_r2r3r4.py::test_r3_welcome5_only_once_per_customer" --runxfail -q
```

## Expected result

The second order is rejected because WELCOME5 was already used by that
customer: **HTTP 400**.

## Actual result

The second order is accepted with the discount again: **HTTP 201**.

## Evidence

```
>       assert second.status_code == 400
E       assert 201 == 400
```

`create_order` calls `coupons.mark_used(...)` but never checks
`coupons.has_used(...)`, so the once-per-customer rule is never enforced.

## Exposing test

`tests/blackbox/test_decision_table_r2r3r4.py::test_r3_welcome5_only_once_per_customer`
(marked `xfail(strict=True)` for DEF-05).

## Severity justification

**High.** A single-use discount can be applied without limit, creating an
unbounded revenue leak and a straightforward abuse path.

## Priority justification

**Medium.** Each misuse is only 5.00 and requires the same authenticated
customer, so exposure per account is bounded in practice; it is still important
before any promotion campaign.

## Suggested fix

Before accepting a coupon, reject it when `coupons.has_used(customer_id, coupon)`
is true. Not applied; defect retained.
