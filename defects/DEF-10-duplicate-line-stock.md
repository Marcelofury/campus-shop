# DEF-10: Duplicate line items bypass the aggregate stock check

| Field | Value |
|-------|-------|
| ID | DEF-10 |
| Rule | R6 (stock is checked when paying) |
| Component | `src/campusshop/service.py` - `OrderService.pay` |
| Status | Open (reported, not fixed) |
| Severity | High |
| Priority | High |

## Environment

CampusShop (Flask) at commit `a2d7026`; Windows; Python 3.14.3; live local
server started by `exploratory/session_probe.py`; default `InMemoryInventory`
and an isolated inventory with `NOTEBOOK` stock set to 5.

## Steps to reproduce

1. Run `.venv\Scripts\python.exe exploratory\session_probe.py`.
2. In the isolated scenario, create an order with **twenty duplicate
   `NOTEBOOK` lines of quantity 2** while `NOTEBOOK` stock is 5. The order is
   accepted because each line is individually valid and the order has 20 lines.
3. Pay the order and read `GET /products`.

The same script also exercises the default catalogue: twenty duplicate `CAP`
lines of quantity 1 against `CAP` stock 0.

## Expected result

R6 says an order cannot be paid if any item is out of stock at payment time.
Quantities for the same SKU must be aggregated before the check, so 40
`NOTEBOOK` units against stock 5 must be rejected (`OutOfStockError`, HTTP 409)
and stock must remain 5. No charge should be taken.

## Actual result

The isolated order is created (`201`), payment succeeds (`200`), and stock moves
from **5 to -35**. Against the default catalogue, twenty `CAP` lines at quantity
1 against stock 0 are also paid successfully and stock moves from **0 to -20**.

## Evidence

From [`reports/exploratory/session-probes.json`](../reports/exploratory/session-probes.json):

```json
"duplicate_line_stock_isolated": {
  "order_status": 201,
  "pay_status": 200,
  "stock_before": 5,
  "stock_after": -35,
  "total": 160.0
}
```

```json
"duplicate_line_stock": {
  "order_status": 201,
  "pay_status": 200,
  "cap_stock_before": 0,
  "cap_stock_after": -20,
  "total": 240.0
}
```

## Root cause

`OrderService.pay` validates and decrements each line independently:

```python
for item in order.items:
    if item["quantity"] > 1 and \
            self.inventory.get_stock(item["sku"]) < item["quantity"]:
        raise OutOfStockError(...)
```

Across duplicate lines, neither the check nor `reduce_stock` aggregates by SKU.
With stock 5 and twenty lines of quantity 2, every per-line check compares
`5 < 2`, which is false, so all lines pass and stock is reduced twenty times.

The isolated scenario deliberately uses quantity 2, so it does **not** depend on
DEF-09 (which skips the stock guard for quantity 1). The default `CAP` scenario
additionally involves DEF-09, but the aggregation gap is independent and remains
even if DEF-09 is fixed.

## Severity justification

**High.** The defect oversells inventory, takes payment for goods that cannot
be supplied, and corrupts stock to a negative value. It is reachable through the
public API with a valid order containing at most 20 lines.

## Priority justification

**High.** It breaks a core business rule at payment time, is easy to trigger,
and directly affects money and inventory. It should be fixed together with the
stock-check work for DEF-09 before release.

## Suggested fix

Aggregate line quantities by SKU before payment, reject when any aggregate
exceeds available stock, and decrement once per SKU using the aggregate. Perform
the check before charging. Not applied; defect retained.

## Reproducer

`exploratory/session_probe.py` (keys `duplicate_line_stock_isolated` and
`duplicate_line_stock`). This exploratory defect is not represented by a
strict-xfail test, so it does not change the automated suite counts.
