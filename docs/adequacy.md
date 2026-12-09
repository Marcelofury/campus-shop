# Test Adequacy and Mutation Testing

Tool: **mutmut 2.5.1** (Python), configured in [`setup.cfg`](../setup.cfg).
Targets: `PricingCalculator` (`src/campusshop/pricing.py`) and
`OrderService` (`src/campusshop/service.py`).

The mutation run uses the fast unit-level suites (not the slow API or browser
tests):

```
python -m pytest -x -q --assert=plain tests/unit tests/whitebox tests/test_smoke.py
```

Reproduce from the repository root with the virtual environment active:

```
mutmut run
mutmut results
mutmut junitxml > reports/mutation/after/mutation.xml
```

On Windows, set `PYTHONIOENCODING=utf-8` so mutmut's emoji output does not fail
on the legacy code page.

## Baseline mutation score (before improvements)

Saved under [`reports/mutation/before/`](../reports/mutation/before/).

| File | Mutants | Killed | Survived | Mutation score |
|------|---------|--------|----------|----------------|
| `pricing.py` | 102 | 76 | 26 | 74.51% |
| `service.py` | 96 | 57 | 39 | 59.38% |
| **Total** | **198** | **133** | **65** | **67.17%** |

The service layer scored lowest because the unit tests only exercise the happy
payment path; order identifiers, coupon usage, lifecycle transitions and
validation boundaries were untested at unit level.

## Analysis of survived mutants

At least five survived mutants from the baseline are analysed below. Mutant IDs
are mutmut's stable identifiers.

### Mutant 25 - `pricing.py:30`, `subtotal > 200.00` changed to `subtotal >= 200.00`

```diff
-            if subtotal > 200.00:
+            if subtotal >= 200.00:
```

**Real gap, blocked by a seeded defect.** No unit test uses a subtotal of
exactly 200.00 with `BULK20`, so the boundary is unpinned. The original `>` is
itself defect DEF-03 (the specification says "200.00 or more"). Killing this
mutant would require either asserting the buggy `>` (blessing the defect) or
asserting the correct `>=`, which fails until DEF-03 is fixed. It is therefore
left as a documented gap rather than encoded into the suite. Still survived
after improvements.

### Mutant 26 - `pricing.py:30`, `subtotal > 200.00` changed to `subtotal > 201.0`

```diff
-            if subtotal > 200.00:
+            if subtotal > 201.0:
```

**Real gap.** A subtotal between 200.00 and 201.00 was never checked, so the
mutant still gives the discount for 200.80. Killed by
`test_bulk20_applies_just_above_200_boundary`, which uses a subtotal of 200.80
and asserts the coupon of 40.16.

### Mutant 36 - `pricing.py:36`, `running < 0` changed to `running <= 0`

```diff
-        if running < 0:
+        if running <= 0:
             running = 0.0
```

**Equivalent mutant.** When `running` is exactly 0, both versions assign 0.0;
for negative values both clamp. There is no input where the observable result
differs, so no test can kill it. Still survived after improvements (correctly).

### Mutant 40 - `pricing.py:39`, `running > 100.00` changed to `running >= 100.00`

```diff
-        if running > 100.00 or customer_type == "STAFF":
+        if running >= 100.00 or customer_type == "STAFF":
```

**Real gap, blocked by a seeded defect.** Shipping at exactly 100.00 is not
asserted. The original `>` is DEF-04 (specification: free shipping at 100.00 or
more), so a spec-based unit test cannot pass yet and a bug-based test would
bless the defect. Left documented. Still survived after improvements.

### Mutant 49 - `pricing.py:45`, `round(subtotal, 2)` changed to `round(subtotal, 3)`

```diff
-            subtotal=round(subtotal, 2),
+            subtotal=round(subtotal, 3),
```

**Equivalent in this domain.** Catalogue prices are two-decimal currency
amounts, so subtotals already have at most two decimals and the extra digit is
a no-op. Killing it would need contrived three-decimal prices that CampusShop
does not sell. Still survived after improvements.

### Mutant 105 - `service.py:14`, `self.coupons = coupons` changed to `self.coupons = None`

```diff
-        self.coupons = coupons
+        self.coupons = None
```

**Real gap.** Every unit test created orders without a coupon, so
`self.coupons` was never touched. Killed by
`test_valid_coupon_is_applied_and_marked_used`, which passes `WELCOME5` through
`create_order` and therefore dereferences the injected repository.

### Mutant 110 - `service.py:18`, `itertools.count(1001)` changed to `itertools.count(1002)`

```diff
-        self._ids = itertools.count(1001)
+        self._ids = itertools.count(1002)
```

**Real gap.** Order identifiers were never asserted. Killed by
`test_order_ids_start_at_1001_and_increment`, which checks `ORD-1001` then
`ORD-1002`.

### Mutant 118 - `service.py:24`, `len(items) <= 20` changed to `len(items) < 20`

```diff
-        if not isinstance(items, list) or not 1 <= len(items) <= 20:
+        if not isinstance(items, list) or not 1 <= len(items) < 20:
```

**Real gap.** The R1 upper boundary of 20 line items was not tested at unit
level. Killed by `test_twenty_line_items_are_accepted`.

### Mutant 167 - `service.py:81`, `raise NotFoundError("order not found")`

```diff
-            raise NotFoundError("order not found")
+            raise NotFoundError("XXorder not foundXX")
```

**Equivalent mutant.** The exception type and status are unchanged; only the
human-readable message text differs, and the message is not part of the
behavioural contract the tests assert. Still survived after improvements.

### Mutant 178 - `service.py:97`, `get_stock(...) < quantity` changed to `<=`

```diff
-                    self.inventory.get_stock(item["sku"]) < item["quantity"]:
+                    self.inventory.get_stock(item["sku"]) <= item["quantity"]:
```

**Real gap.** No test bought exactly the remaining stock, so the equality case
was unpinned. Killed by `test_pay_allows_buying_the_entire_stock` (stock 2,
quantity 2 must succeed).

## Tests added and new score

Added `tests/unit/test_adequacy_mutants.py` with 11 tests covering:

- the BULK20 boundary just above 200 and the loyalty BULK20 boundary at 200;
- the valid-coupon path including `mark_used`;
- order identifier sequence and per-item `unit_price` recording;
- the 20-line-item upper boundary and non-string SKU rejection;
- paying for the entire remaining stock;
- `ship`, `deliver` and `cancel` lifecycle transitions.

These killed **23 previously surviving mutants**:
26, 77, 78, 105, 110, 118, 122, 123, 125, 133, 136, 139, 144, 178, 187, 188,
190, 191, 192, 194, 195, 196, 198.

Saved under [`reports/mutation/after/`](../reports/mutation/after/).

| File | Mutants | Killed | Survived | Mutation score |
|------|---------|--------|----------|----------------|
| `pricing.py` | 102 | 79 | 23 | 77.45% |
| `service.py` | 96 | 77 | 19 | 80.21% |
| **Total** | **198** | **156** | **42** | **78.79%** |

Overall mutation score improved from **67.17% to 78.79%** (+23 killed mutants).

The remaining 42 survivors are dominated by equivalent mutants (rounding
precision, `0` clamps, and error-message text) and by boundaries that are
blocked by open seeded defects (DEF-01, DEF-03, DEF-04, DEF-06), which should be
revisited after those defects are fixed.

## Why high branch coverage does not guarantee a good suite

Branch coverage records that each decision edge was executed, not that the
outcome was asserted. Our white-box suite reached 100% branch coverage of
`PricingCalculator.calculate_total`, yet mutant 25 changes `subtotal > 200.00`
to `>=` and survives because no test checks the exact 200.00 boundary, while
mutant 36 flips `running < 0` to `<= 0` because both behave identically at
zero. Rounding-precision mutants also survived despite every branch being
taken. Coverage proves the code ran; mutation testing proves the assertions
would notice a change. After adding boundary, coupon, identifier,
stock-equality and lifecycle assertions we killed 23 more mutants, raising the
score from 67.17% to 78.79%, with almost no change in branch coverage.
