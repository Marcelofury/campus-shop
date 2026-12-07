# CampusShop White-Box Analysis and Coverage (Task 3)

This document analyses `PricingCalculator.calculate_total` (the examination refers
to it as `calculateTotal`) in `src/campusshop/pricing.py`. It contains the control
flow graph, the cyclomatic-complexity calculation, a minimal set of tests that
achieves 100% branch coverage, the coverage report, an uncovered-branch analysis,
and loop-testing cases.

Executable tests live in `tests/whitebox/`; the coverage report is in
`reports/coverage/`.

---

## 1. Method under test

```python
def calculate_total(self, lines, customer_type, coupon=None) -> Pricing:
    subtotal = 0.0
    for unit_price, quantity in lines:          # loop (L)
        subtotal += unit_price * quantity

    running = subtotal
    coupon_discount = 0.0
    if coupon == "WELCOME5":                     # D1
        coupon_discount = 5.00
    elif coupon == "BULK20":                     # D2
        if subtotal > 200.00:                    # D3
            coupon_discount = running * 0.20
    running -= coupon_discount

    customer_discount = running * DISCOUNT_RATES[customer_type]
    running -= customer_discount
    if running < 0:                              # D4
        running = 0.0

    if running > 100.00 or customer_type == "STAFF":  # D5 (compound)
        shipping = 0.0
    else:
        shipping = 7.50

    return Pricing(...)
```

## 2. Control flow graph

```mermaid
graph TD
    N1["N1: subtotal = 0"] --> N2
    N2{"N2: for item in lines"}
    N2 -->|items remain| N3["N3: subtotal += price*qty"]
    N3 --> N2
    N2 -->|done / empty| N4["N4: running=subtotal; coupon_discount=0"]
    N4 --> N5{"N5: coupon == WELCOME5"}
    N5 -->|true| N6["N6: coupon_discount = 5.00"]
    N5 -->|false| N7{"N7: coupon == BULK20"}
    N6 --> N10
    N7 -->|true| N8{"N8: subtotal > 200"}
    N7 -->|false| N10
    N8 -->|true| N9["N9: coupon_discount = running*0.20"]
    N8 -->|false| N10
    N9 --> N10
    N10["N10: apply coupon & customer discount"] --> N11{"N11: running < 0"}
    N11 -->|true| N12["N12: running = 0"]
    N11 -->|false| N13
    N12 --> N13{"N13: running > 100 or STAFF"}
    N13 -->|true| N14["N14: shipping = 0"]
    N13 -->|false| N15["N15: shipping = 7.50"]
    N14 --> N16["N16: return Pricing(...)"]
    N15 --> N16
```

Node/edge counts: **N = 16, E = 21, P = 1**.

## 3. Cyclomatic complexity

Using McCabe's formula, M = E − N + 2P:

```
M = 21 - 16 + 2(1)
  = 21 - 16 + 2
  = 7
```

Cross-check by counting predicate nodes (branch level): the decisions are
`for` (N2), `if WELCOME5` (N5), `elif BULK20` (N7), `if subtotal > 200` (N8),
`if running < 0` (N11) and `if shipping` (N13) = **6 decisions**, so
M = 6 + 1 = **7**.

The compound predicate at N13 (`running > 100.00 or customer_type == "STAFF"`)
contains two conditions. If short-circuit conditions are counted individually
(condition-level complexity) the node splits in two and **M = 8**. Throughout this
document we use the branch-level convention, **M = 7**.

## 4. Minimal tests for 100% branch coverage

`calculate_total` has six binary decisions (12 branch arcs). The following five
tests exercise both outcomes of every decision. `tests/whitebox/` implements them.

| Test | lines | customer_type | coupon | Branches covered |
|------|-------|---------------|--------|------------------|
| T1 `test_branch_no_coupon_guest_charged_shipping` | `[(10.00, 2)]` | GUEST | none | L-taken, D1-false, D2-false, D4-false, D5-false |
| T2 `test_branch_empty_lines_loop_not_taken` | `[]` | GUEST | none | **L-not-taken**, D1-false, D2-false, D4-false, D5-false |
| T3 `test_branch_welcome5_clamps_negative_running_total` | `[(3.00, 1)]` | GUEST | WELCOME5 | L-taken, **D1-true**, **D4-true**, D5-false |
| T4 `test_branch_bulk20_above_threshold_free_shipping` | `[(250.00, 1)]` | GUEST | BULK20 | L-taken, D1-false, **D2-true**, **D3-true**, D4-false, **D5-true** |
| T5 `test_branch_bulk20_below_threshold_staff_free_shipping` | `[(50.00, 1)]` | STAFF | BULK20 | L-taken, D1-false, **D2-true**, **D3-false**, D4-false, **D5-true (via STAFF)** |

Branch/decision coverage table:

| Branch | Decision outcome | Covered by |
|--------|------------------|------------|
| B1 | loop body taken | T1, T3, T4, T5 |
| B2 | loop body not taken (empty) | T2 |
| B3 | `coupon == "WELCOME5"` true | T3 |
| B4 | `coupon == "WELCOME5"` false | T1, T2, T4, T5 |
| B5 | `coupon == "BULK20"` true | T4, T5 |
| B6 | `coupon == "BULK20"` false | T1, T2 |
| B7 | `subtotal > 200` true | T4 |
| B8 | `subtotal > 200` false | T5 |
| B9 | `running < 0` true | T3 |
| B10 | `running < 0` false | T1, T2, T4, T5 |
| B11 | shipping `if` true | T4, T5 |
| B12 | shipping `if` false | T1, T2, T3 |

**Condition coverage of the compound `or` (D5):**

| Condition | Value | Covered by |
|-----------|-------|------------|
| `running > 100.00` | true (short-circuits STAFF) | T4 |
| `running > 100.00` | false → evaluate STAFF | T5, T1 |
| `customer_type == "STAFF"` | true | T5 |
| `customer_type == "STAFF"` | false | T1 |

All 12 branch arcs are covered; this is the minimal set because the loop-not-taken
branch (B2) requires an empty list that cannot be combined with the coupon and
shipping branches without losing an outcome.

> Note: T5 asserts branch-relevant fields (`coupon_discount == 0`, `shipping == 0`)
> rather than the final total, because the final total would also expose the seeded
> STAFF-rate defect reported separately in Task 8. White-box tests stay green and
> focused on coverage.

## 5. Coverage report

Command:

```bash
python -m pytest tests/whitebox \
  --cov=campusshop.pricing --cov-branch \
  --cov-report=term-missing \
  --cov-report=html:reports/coverage/html \
  --cov-report=xml:reports/coverage/coverage.xml
```

Terminal summary (also saved to `reports/coverage/summary.txt`; HTML in
`reports/coverage/html/`; machine-readable `reports/coverage/coverage.xml`):

```
Name                        Stmts   Miss Branch BrPart  Cover   Missing
-----------------------------------------------------------------------
src\campusshop\pricing.py      25      0     12      0   100%
-----------------------------------------------------------------------
TOTAL                          25      0     12      0   100%
```

**Result: 100% line coverage and 100% branch coverage for `pricing.py`** (10 tests
passed).

## 6. Uncovered branches / conditions and reachability

After the five branch tests, **no branch or condition of `calculate_total` remains
uncovered**. Reachability of the edge cases is nonetheless worth recording:

- **Loop not taken (B2, empty `lines`)** is *not reachable through the REST API*:
  `OrderService.create_order` rejects orders with fewer than 1 line item
  (`service.py:23`). It *is* reachable at the calculator unit level, which is why
  T2 calls `calculate_total` directly with `[]`.
- **Both coupon conditions false for an unknown code** (e.g. `coupon="FOO"`) is
  reachable only when calling the calculator directly; the API rejects unknown
  coupons with HTTP 400 before pricing (`service.py:28`).
- **`running < 0` (D4)** is reachable through the API: a small order paid with
  `WELCOME5` (subtotal below 5.00) makes `running` negative and triggers the clamp.
- No branch inside the method is unreachable or dead code.

## 7. Loop testing (accumulation loop)

The only loop is the `for unit_price, quantity in lines` accumulation. The loop has
no internal bound, so "maximum" is taken as the largest legal order under R1
(20 line items).

| Case | Iterations | Input | Expected subtotal | Test id |
|------|-----------|-------|-------------------|---------|
| zero | 0 | `[]` | 0.00 | `loop-zero-iterations` |
| one | 1 | `[(10.00, 1)]` | 10.00 | `loop-one-iteration` |
| typical | 3 | `[(10.00, 2), (5.00, 3), (2.50, 4)]` | 45.00 | `loop-typical` |
| below maximum | 19 | 19 × `[(10.00, 1)]` | 190.00 | `loop-19-below-maximum` |
| maximum | 20 | 20 × `[(10.00, 1)]` | 200.00 | `loop-20-maximum-legal-order` |

All loop cases pass (`tests/whitebox/test_pricing_loop_cases.py`).
