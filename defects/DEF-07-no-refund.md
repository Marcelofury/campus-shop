# DEF-07: Cancelling a paid order does not refund the customer

| Field | Value |
|-------|-------|
| ID | DEF-07 |
| Rule | R5 (state transitions / payment) |
| Component | `src/campusshop/service.py` - `cancel_order` |
| Status | Open (reported, not fixed) |
| Severity | High |
| Priority | High |

## Environment

CampusShop (Flask) at commit `bd8bf3c`; Windows; Python 3.14.3; pytest 9.2.0;
in-process Flask test client; `SpyPaymentGateway` records `charges` and
`refunds`; inventory `BBB` = 5.00 (two units + 7.50 shipping = 17.50).

## Steps to reproduce

1. `POST /orders` with header `X-Customer-Id: alice` and body
   `{"customer_type": "GUEST", "items": [{"sku": "BBB", "quantity": 2}]}`
   - order total 17.50.
2. `POST /orders/{id}/pay` - 200, gateway charges 17.50 and returns a
   `payment_ref` (`pay_ORD-1001`).
3. `POST /orders/{id}/cancel` - 200, status becomes `CANCELLED`.

Automated:

```
.venv\Scripts\python.exe -m pytest "tests/blackbox/test_state_transition_r5.py::test_st_paid_to_cancelled_calls_refund" --runxfail -q
```

## Expected result

Cancelling a PAID order transitions it to CANCELLED **and** calls
`gateway.refund(payment_ref, amount)` exactly once, so
`gateway.refunds == [("pay_ORD-1001", 17.50)]`.

## Actual result

The order becomes CANCELLED but no refund is issued:
`gateway.refunds == []`. The customer has paid and the money is not returned.

## Evidence

```
>       assert gateway.refunds == [(payment_ref, charged_amount)]
E       AssertionError: assert [] == [('pay_ORD-1001', 17.5)]
```

`cancel_order` only sets the status and never inspects the previous status or
the stored `payment_ref`. A duplicate strict-xfail unit test exists in
`tests/unit/test_order_service_doubles.py`.

## Exposing test

`tests/blackbox/test_state_transition_r5.py::test_st_paid_to_cancelled_calls_refund`
(marked `xfail(strict=True)` for DEF-07).

## Severity justification

**High.** The customer is charged for a cancelled order; this is a direct
financial loss and a potential legal/consumer-protection problem.

## Priority justification

**High.** Money leaves the customer without a compensating return, on a normal
user action (cancel after payment). It must be fixed before release.

## Suggested fix

In `cancel_order`, when the previous status is `PAID`, call
`gateway.refund(order.payment_ref, order.total)` before/with setting
`CANCELLED`. Not applied; defect retained.

## Root cause analysis

See the 5 Whys in `docs/static-analysis.md`.
