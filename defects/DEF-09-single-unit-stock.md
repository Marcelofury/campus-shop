# DEF-09: A single-unit order for out-of-stock goods is not blocked

| Field | Value |
|-------|-------|
| ID | DEF-09 |
| Rule | R6 (stock is checked when paying) |
| Component | `src/campusshop/service.py` - `pay_order` |
| Status | Open (reported, not fixed) |
| Severity | High |
| Priority | Low |

## Environment

CampusShop (Flask) at commit `bd8bf3c`; Windows; Python 3.14.3; pytest 9.2.0;
unit level with `StubInventory` (`MUG` price 8.50, stock 0) and a
`Mock(spec=PaymentGateway)`.

## Steps to reproduce

1. Create an order for one unit of `MUG` while its stock is 0
   (`make_order(service, quantity=1)`).
2. Call `service.pay_order(order_id)`.

Automated:

```
.venv\Scripts\python.exe -m pytest "tests/unit/test_order_service_doubles.py::test_pay_single_out_of_stock_item_is_rejected" --runxfail -q
```

## Expected result

R6 says payment must verify stock, so paying raises **`OutOfStockError`** and
the gateway is not charged.

## Actual result

No exception is raised and the payment proceeds, selling an item that is not
in stock.

## Evidence

```
>       with pytest.raises(OutOfStockError):
E       Failed: DID NOT RAISE OutOfStockError
```

The guard is written as `if quantity > 1 and stock < quantity`, so a line with
quantity 1 skips the stock check entirely.

## Exposing test

`tests/unit/test_order_service_doubles.py::test_pay_single_out_of_stock_item_is_rejected`
(marked `xfail(strict=True)` for DEF-09).

## Severity justification

**High.** This is the required high-severity/low-priority case: it oversells
unavailable stock and can take payment for goods that cannot be shipped, which
corrupts inventory and creates customer disputes.

## Priority justification

**Low.** Despite the high impact, the trigger is narrow - only quantity 1 at
exactly zero stock - and other quantities are already guarded, so the real-world
frequency and per-order value are low. It should be scheduled after the
payment, refund and pricing defects rather than hot-fixed.

## Suggested fix

Drop the `quantity > 1` condition and always reject when
`stock < quantity` (`quantity` 1 included). Not applied; defect retained.
