# Static Analysis and Defect Triage

## 1. Purpose and scope

This document records the static-analysis pass over CampusShop, the triage of
the findings (true positive, false positive, won't-fix), the top five findings
with decisions, and a root-cause analysis of one defect (DEF-07). It complements
the defect reports in [`defects/`](../defects/README.md).

Analysed code: `src/campusshop/` (application) and `tests/` (where noted).
Tool versions are those pinned in the project virtual environment.

## 2. Tools and configuration

| Tool | Version | Configuration / invocation | Scope |
|------|---------|----------------------------|-------|
| Ruff (configured) | see `.venv` | `ruff.toml`: `select = ["E4","E7","E9","F","I"]` | `src` + `tests` |
| Ruff (extended audit) | see `.venv` | `--select "B,S,SIM,RET,PIE,C4,RUF,PL"` | `src` |
| Bandit | 1.9.4 | `bandit -r src` | `src` |

Reproduction commands (Windows PowerShell, from the repo root):

```
.venv\Scripts\python.exe -m ruff check src tests
.venv\Scripts\python.exe -m ruff check src --select "B,S,SIM,RET,PIE,C4,RUF,PL"
.venv\Scripts\python.exe -m bandit -r src
```

Raw output is stored in `reports/static-analysis/`:
`ruff-configured.txt`, `ruff-extended.txt`, `bandit.txt`, `bandit.json`.

## 3. Results summary

| Run | Findings |
|-----|----------|
| Ruff, configured CI rules | **0** (`All checks passed!`) |
| Bandit, security | **1** (B608, Medium severity / Low confidence, CWE-89) |
| Ruff, extended bug/security rules | **11** |

The configured Ruff profile is intentionally narrow (pycodestyle errors,
Pyflakes, import sorting), so it is clean. The extended audit and Bandit surface
the security and maintainability findings below. The `S608` Ruff finding is the
same issue as Bandit `B608`, so the two tools corroborate each other.

## 4. Top five findings and decisions

| # | Tool / rule | Location | Finding | Triage | Decision |
|---|-------------|----------|---------|--------|----------|
| 1 | Bandit B608 / Ruff S608 | `src/campusshop/coupons.py:14` | SQL built with an f-string | **True positive** | Fix: use a parameterized query before release |
| 2 | Ruff PLR2004 | `src/campusshop/pricing.py:30` | Magic value `200.00` (BULK20 threshold) | **True positive** | Fix with DEF-03 using a named constant |
| 3 | Ruff PLR2004 | `src/campusshop/service.py:61` | Magic value `50` (quantity bound) | **True positive** | Fix with DEF-06 using a named constant |
| 4 | Ruff SIM102 | `src/campusshop/pricing.py:29` | Nested `if` for coupon + threshold | **Won't-fix** | Cosmetic; merging would mix two rules and hurt readability |
| 5 | Ruff SIM108 | `src/campusshop/pricing.py:39` | Suggests a ternary for shipping | **False positive** | Explicit `if/else` is clearer; the suggested ternary is less readable |

Triage definitions: **true positive** = a real defect/risk worth acting on;
**false positive** = the tool flags code that is correct or whose suggested
change is undesirable; **won't-fix** = a real observation accepted as-is for now.

### 4.1 SQL injection in coupon lookup (B608 / S608) - true positive

`CouponRepository.exists` interpolates the coupon string into SQL:

```python
query = f"SELECT code FROM coupons WHERE code = '{code}'"
return self._db.execute(query).fetchone() is not None
```

`code` comes from the request body, so a value such as `x' OR '1'='1` changes the
query and can make an unknown coupon appear valid. Bandit rates it Medium
severity / Low confidence; the lower confidence reflects the in-memory database,
but the construction pattern is the real issue. **Decision:** fix by passing the
value as a query parameter (`WHERE code = ?`) and validate the coupon against an
allow-list. The SQL path is exercised by every order with a coupon, so this is
the highest-value finding.

### 4.2 Magic value 200.00 for BULK20 (PLR2004) - true positive

The threshold is an unnamed literal and is also the site of DEF-03
(`>` instead of `>=`). Extracting a named constant (for example
`BULK20_MIN_SUBTOTAL = 200.00`) removes the magic number and gives the boundary
one authoritative definition. **Decision:** fix together with DEF-03.

### 4.3 Magic value 50 for quantity (PLR2004) - true positive

The quantity bound is a literal in `_validate_item`, and it is also where DEF-06
lives (`qty < 50` instead of `qty <= 50`). A named `MAX_QUANTITY_PER_LINE = 50`
makes the rule explicit and testable at the boundary. **Decision:** fix with
DEF-06.

### 4.4 Nested `if` for BULK20 (SIM102) - won't-fix

```python
elif coupon == "BULK20":
    if subtotal > 200.00:
        ...
```

The nested form keeps coupon selection and threshold eligibility as two
separate decisions, which mirrors the rules in the test plan. Collapsing it into
one condition would obscure the intent and is purely cosmetic. **Decision:**
won't-fix (style only, no behaviour change). The underlying `>` bug is handled
as DEF-03.

### 4.5 Ternary suggestion for shipping (SIM108) - false positive

Ruff proposes:

```python
shipping = 0.0 if running > 100.00 or customer_type == "STAFF" else 7.5
```

The existing `if/else` block is easier to read and to change, and the rule's
suggestion would make the threshold logic denser. The code is correct here
(ignoring the separate DEF-04 boundary), so there is nothing to repair.
**Decision:** false positive; suppress the rule locally if it becomes noisy.

## 5. Remaining findings (not in the top five)

| Rule | Location | Finding | Triage | Decision |
|------|----------|---------|--------|----------|
| PLR2004 | `pricing.py:39` | Magic `100.00` (free-shipping threshold) | True positive | Fix with DEF-04 via a named constant |
| PLR2004 | `pricing.py:72` | Magic `200.00` in the R7 loyalty path | True positive | Consolidate with the BULK20 constant from 4.2 |
| PLR2004 | `pricing.py:78` | Magic `100.00` in the R7 loyalty path | True positive | Consolidate with the shipping constant from 5.1 |
| PLR2004 | `service.py:24` | Magic `20` (maximum lines per order) | True positive | Extract `MAX_LINES_PER_ORDER = 20` (low risk) |
| SIM108 | `pricing.py:78` | Same ternary suggestion in the R7 path | False positive | Same rationale as 4.5 |
| PLR2004 | `gateways.py:43` | Magic `500.00` (simulated decline limit) | Won't-fix | Test-harness/simulation constant, not a business rule under test; extracting it adds no safety |

No Bandit findings of High severity were reported; total code scanned was 371
lines with 0 `#nosec` suppressions.

## 6. Root cause analysis: DEF-07 (no refund on paid cancellation)

Method: **5 Whys**.

| # | Why? | Answer |
|---|------|--------|
| 1 | Why is the customer not refunded when a PAID order is cancelled? | `cancel_order` sets the status to `CANCELLED` but never calls `gateway.refund`. |
| 2 | Why does it not call `refund`? | The method performs only a status transition; it does not branch on the previous status or use the stored `payment_ref`. |
| 3 | Why is the payment reference unused on cancel? | Cancellation was implemented as a shortcut for the CREATED case and was never extended to the PAID case with a compensating action. |
| 4 | Why was that gap not caught? | No passing test enforced the refund; the only test that covers it is a *strict xfail*, so CI accepts the failure as a known defect. |
| 5 | Why was a known-defect xfail accepted? | The defect is intentionally seeded for this exercise and the suite is designed to keep known defects visible without blocking the build. |

**Root cause:** the cancel transition is incomplete - it changes state without
performing the compensating refund (and stock restore) required for a paid order,
and no enforced regression test guards the money path. **Corrective action:**
execute the refund for `PAID -> CANCELLED`, keep `SHIPPED` non-cancellable
(DEF-08), and convert the strict-xfail test into a passing test once fixed.

## 7. Conclusion

The configured Ruff profile passes, but the wider audit and Bandit identify one
security-relevant finding (SQL construction) and several maintainability
findings, two of which coincide with functional boundary defects (DEF-03,
DEF-04, DEF-06). The most urgent follow-up is the parameterized coupon query;
the magic-number findings should be resolved together with their corresponding
defect fixes, and the two style suggestions are rejected or deferred. Known
functional defects stay documented and open, each linked to an exposing test.
