# DEF-08: A SHIPPED order can still be cancelled

| Field | Value |
|-------|-------|
| ID | DEF-08 |
| Rule | R5 (allowed state transitions) |
| Component | `src/campusshop/service.py` - `cancel_order` |
| Status | Open (reported, not fixed) |
| Severity | High |
| Priority | Medium |

## Environment

CampusShop (Flask) at commit `bd8bf3c`; Windows; Python 3.14.3; pytest 9.2.0;
in-process Flask test client; inventory `BBB` = 5.00.

## Steps to reproduce

1. `POST /orders` with header `X-Customer-Id: alice` and body
   `{"customer_type": "GUEST", "items": [{"sku": "BBB", "quantity": 2}]}`.
2. `POST /orders/{id}/pay` - 200.
3. `POST /orders/{id}/ship` - 200.
4. `POST /orders/{id}/cancel`.

Automated:

```
.venv\Scripts\python.exe -m pytest "tests/blackbox/test_state_transition_r5.py::test_st_cancel_from_shipped_is_invalid" --runxfail -q
```

## Expected result

R5 forbids cancelling a SHIPPED order: the transition is rejected with
**HTTP 409** and the order stays SHIPPED.

## Actual result

The cancel succeeds with **HTTP 200** and the order becomes CANCELLED even
though it has already shipped.

## Evidence

```
>       assert cancel(client, order["id"]).status_code == 409
E       AssertionError: assert 200 == 409
```

`cancel_order` accepts both `CREATED` and `SHIPPED` as source states and does
not restore stock for the shipped order.

## Exposing test

`tests/blackbox/test_state_transition_r5.py::test_st_cancel_from_shipped_is_invalid`
(marked `xfail(strict=True)` for DEF-08).

## Severity justification

**High.** A shipped order can be cancelled, leaving fulfilment, stock and
finance inconsistent (goods in transit but the order cancelled and stock not
released). It also breaks the documented state machine.

## Priority justification

**Medium.** It requires a specific pay-then-ship-then-cancel sequence rather
than occurring by accident, but the resulting inconsistency is severe, so it
should be fixed before release, after the direct-refund defect.

## Suggested fix

Restrict `cancel_order` to the source state(s) allowed by R5 (`CREATED`, and
`PAID` with a refund) and return 409 otherwise. Not applied; defect retained.
