# CampusShop Black-Box Test Design (Task 2)

This document derives black-box tests for the CampusShop order service using three
techniques from Unit 3: equivalence partitioning with boundary value analysis (R1),
a decision table (pricing rules R2, R3, R4) and state transition testing (R5).

All values are derived from the **specification** (README business rules), not from
the implementation. Where the current build disagrees with the specification, the
corresponding test fails and the failure is reported as a defect (see Task 8).

The executable form of every table below lives in `tests/blackbox/`:

| Technique | Test module |
|-----------|-------------|
| Equivalence partitioning + BVA (R1) | `test_ep_bva_r1_quantity.py` |
| Decision table (R2, R3, R4) | `test_decision_table_r2r3r4.py` |
| State transition (R5) | `test_state_transition_r5.py` |

Catalogue used by the black-box tests (injected so that subtotals are exact):

| SKU | Unit price | Stock |
|-----|-----------|-------|
| AAA | 10.00 | 1000 |
| BBB | 5.00 | 1000 |
| CAP | 12.00 | 0 |

---

## 1. Equivalence partitioning and boundary value analysis for R1

> R1: Each line item quantity must be between **1 and 50 inclusive**. An order has
> between **1 and 20** line items.

R1 constrains two independent inputs, so each is analysed separately.

### 1.1 Line-item quantity

Equivalence partitions:

| Partition | Description | Representative values |
|-----------|-------------|------------------------|
| P1 | Invalid, too low | `-1`, `0` |
| P2 | Valid range | `1` … `50` |
| P3 | Invalid, too high | `51` |
| P4 | Invalid, wrong type | `1.5` (float), `true` (bool), `"2"` (string) |

Boundary values (lower: 1, upper: 50):

| Boundary | Value | Expected |
|----------|-------|----------|
| just below lower | 0 | rejected (400) |
| lower boundary | 1 | accepted |
| just above lower | 2 | accepted |
| interior | 49 | accepted |
| upper boundary | 50 | accepted |
| just above upper | 51 | rejected (400) |
| below range | -1 | rejected (400) |

### 1.2 Number of line items

| Partition | Description | Representative values |
|-----------|-------------|------------------------|
| L1 | Invalid, too few | 0 |
| L2 | Valid range | 1 … 20 |
| L3 | Invalid, too many | 21 |

| Boundary | Value | Expected |
|----------|-------|----------|
| just below lower | 0 items | rejected (400) |
| lower boundary | 1 item | accepted |
| upper boundary | 20 items | accepted |
| just above upper | 21 items | rejected (400) |

### 1.3 Derived test cases (14 cases ≥ 12 required)

| # | Technique | Quantity per item | Number of items | Expected |
|---|-----------|-------------------|-----------------|----------|
| TC-B1 | BVA | -1 | 1 | 400 |
| TC-B2 | BVA | 0 | 1 | 400 |
| TC-B3 | BVA | 1 | 1 | 201 |
| TC-B4 | BVA | 2 | 1 | 201 |
| TC-B5 | BVA | 49 | 1 | 201 |
| TC-B6 | BVA | 50 | 1 | 201 |
| TC-B7 | BVA | 51 | 1 | 400 |
| TC-B8 | EP (wrong type) | `1.5` | 1 | 400 |
| TC-B9 | EP (wrong type) | `true` | 1 | 400 |
| TC-B10 | EP (wrong type) | `"2"` | 1 | 400 |
| TC-B11 | BVA | 1 | 0 | 400 |
| TC-B12 | BVA | 1 | 1 | 201 |
| TC-B13 | BVA | 1 | 20 | 201 |
| TC-B14 | BVA | 1 | 21 | 400 |

The specification makes **quantity 50 valid**; the current implementation rejects it
(`1 <= qty < 50`), so TC-B6 is expected to expose that defect.

---

## 2. Decision table for pricing rules R2, R3 and R4

> R2: GUEST 0%, STUDENT 10%, STAFF 15% off the subtotal.
> R3: `WELCOME5` = 5.00 off, once per customer. `BULK20` = 20% off only when the
> subtotal is **≥ 200.00**. One coupon per order; coupons apply **after** the
> customer-type discount.
> R4: Shipping is free when the discounted total is **≥ 100.00** or the customer is
> STAFF; otherwise 7.50.

Pricing order per specification:

```
customer_discount = subtotal * type_rate
after_type        = subtotal - customer_discount
coupon_discount   = WELCOME5 -> 5.00
                    BULK20   -> after_type * 0.20   if subtotal >= 200 else 0
after_coupon      = max(0, after_type - coupon_discount)
shipping          = 0 if (after_coupon >= 100 or type == STAFF) else 7.50
total             = round(after_coupon + shipping, 2)
```

### 2.1 Conditions

- **C1 Customer type:** GUEST / STUDENT / STAFF (3 values).
- **C2 Coupon:** none / WELCOME5 / BULK20 (3 values).
- **C3 Subtotal threshold:** only meaningful for BULK20, split into `< 200` and
  `>= 200`, giving 4 coupon cases.
- **C4 Shipping threshold:** not an independent input; it is derived from the
  discounted total and is shown as an action.

3 customer types × 4 coupon cases = **12 rules**.

### 2.2 Impossible combinations and merges

- No combination is logically impossible, so none is removed as a whole rule.
- C3 is a *don't-care* for `none` and `WELCOME5`.
- For the coupon-discount action, `BULK20 with subtotal < 200` (0 discount) is
  equivalent to `none`; the rules are kept distinct only because the order records
  the coupon code (R3 traceability). The equivalent rows are marked with the same
  action values.

### 2.3 Decision table (representative cart shown per rule)

Subtotals are produced with SKU AAA at 10.00: 9 units = 90.00, 25 units = 250.00.

| Rule | C1 Type | C2 Coupon | Subtotal | Customer disc. | Coupon disc. | After coupon | C4 Shipping | Expected total |
|------|---------|-----------|----------|----------------|--------------|--------------|-------------|----------------|
| R1 | GUEST | none | 90.00 | 0.00 | 0.00 | 90.00 | 7.50 | **97.50** |
| R2 | STUDENT | none | 90.00 | 9.00 | 0.00 | 81.00 | 7.50 | **88.50** |
| R3 | STAFF | none | 90.00 | 13.50 | 0.00 | 76.50 | 0.00 | **76.50** |
| R4 | GUEST | WELCOME5 | 90.00 | 0.00 | 5.00 | 85.00 | 7.50 | **92.50** |
| R5 | STUDENT | WELCOME5 | 90.00 | 9.00 | 5.00 | 76.00 | 7.50 | **83.50** |
| R6 | STAFF | WELCOME5 | 90.00 | 13.50 | 5.00 | 71.50 | 0.00 | **71.50** |
| R7 | GUEST | BULK20 < 200 | 90.00 | 0.00 | 0.00 | 90.00 | 7.50 | **97.50** |
| R8 | STUDENT | BULK20 < 200 | 90.00 | 9.00 | 0.00 | 81.00 | 7.50 | **88.50** |
| R9 | STAFF | BULK20 < 200 | 90.00 | 13.50 | 0.00 | 76.50 | 0.00 | **76.50** |
| R10 | GUEST | BULK20 ≥ 200 | 250.00 | 0.00 | 50.00 | 200.00 | 0.00 | **200.00** |
| R11 | STUDENT | BULK20 ≥ 200 | 250.00 | 25.00 | 45.00 | 180.00 | 0.00 | **180.00** |
| R12 | STAFF | BULK20 ≥ 200 | 250.00 | 37.50 | 42.50 | 170.00 | 0.00 | **170.00** |

Worked example (R5, coupon after discount): subtotal 90.00 − 10% = 81.00; − 5.00
WELCOME5 = 76.00; below 100.00 so + 7.50 shipping = **83.50**.

### 2.4 Threshold boundary cases (BVA on R3 and R4)

| # | Scenario | Subtotal | Expected | Rationale |
|---|----------|----------|----------|-----------|
| DT-T1 | GUEST, BULK20, subtotal exactly 200.00 | 200.00 | total **160.00**, coupon 40.00 | R3 uses ≥ 200 |
| DT-T2 | GUEST, BULK20, subtotal 195.00 | 195.00 | total **195.00**, coupon 0.00 | below 200, no coupon |
| DT-T3 | GUEST, none, discounted total exactly 100.00 | 100.00 | shipping **0.00**, total **100.00** | R4 uses ≥ 100 |
| DT-T4 | GUEST, none, discounted total 95.00 | 95.00 | shipping **7.50**, total **102.50** | below 100, charged |

### 2.5 R3 single-use rule

`WELCOME5` may be used **once per customer** (R3). A second order by the same
customer using `WELCOME5` must be rejected with 400.

---

## 3. State transition testing for R5

> R5: States are `CREATED`, `PAID`, `SHIPPED`, `DELIVERED`, `CANCELLED`.
> Cancellation is allowed only from `CREATED` and `PAID`. Cancelling a `PAID` order
> refunds the payment through the `PaymentGateway`.

Events: `pay`, `ship`, `deliver`, `cancel`.

### 3.1 State machine (valid transitions only)

```
                pay                 ship                deliver
   CREATED ----------> PAID ------------> SHIPPED ------------> DELIVERED
      |                 |                     |
      | cancel          | cancel (refund)     | cancel  (INVALID per R5)
      v                 v                     v
   CANCELLED         CANCELLED             CANCELLED  <-- not allowed
```

### 3.2 State transition table (5 states × 4 events)

`✓` = valid transition (HTTP 200, new state), `✗` = invalid (HTTP 409).

| From \ Event | pay | ship | deliver | cancel |
|--------------|-----|------|---------|--------|
| **CREATED**   | PAID ✓ | ✗ | ✗ | CANCELLED ✓ |
| **PAID**      | ✗ | SHIPPED ✓ | ✗ | CANCELLED ✓ (refund) |
| **SHIPPED**   | ✗ | ✗ | DELIVERED ✓ | ✗ (spec: not allowed) |
| **DELIVERED** | ✗ | ✗ | ✗ | ✗ |
| **CANCELLED** | ✗ | ✗ | ✗ | ✗ |

### 3.3 Derived tests

Valid transitions (each must be covered):

| # | Path | Expected |
|---|------|----------|
| ST-V1 | CREATED --pay--> PAID | 200, status PAID |
| ST-V2 | CREATED --cancel--> CANCELLED | 200, status CANCELLED |
| ST-V3 | PAID --ship--> SHIPPED | 200, status SHIPPED |
| ST-V4 | PAID --cancel--> CANCELLED | 200, status CANCELLED, **refund recorded** |
| ST-V5 | SHIPPED --deliver--> DELIVERED | 200, status DELIVERED |

Invalid transitions (≥ 4 required):

| # | Path | Expected |
|---|------|----------|
| ST-I1 | CREATED --ship--> | 409 |
| ST-I2 | PAID --deliver--> | 409 |
| ST-I3 | PAID --pay--> (double pay) | 409 |
| ST-I4 | SHIPPED --cancel--> | **409** (current build returns 200 — defect) |
| ST-I5 | DELIVERED --cancel--> | 409 |
| ST-I6 | CANCELLED --pay--> | 409 |
| ST-I7 | CANCELLED --cancel--> (double cancel) | 409 |

The refund assertion in ST-V4 (verify `PaymentGateway.refund(payment_ref, amount)`
was called once with the charged reference and the order total) is currently not
satisfied by the build, because cancellation never calls `refund`.
