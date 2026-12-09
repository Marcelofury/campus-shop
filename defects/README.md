# Defect Reports

Defects found in CampusShop by the black-box, white-box and integration suites.
Each defect has its own report; every report records the strict-xfail test that
exposes it, so the failure can be reproduced with `--runxfail`. All defects are
**open** (reported, not fixed) by design for this examination.

| ID | Title | Severity | Priority | Exposing test |
|----|-------|----------|----------|---------------|
| [DEF-01](DEF-01-staff-discount.md) | STAFF discount is 5% instead of 15% | High | High | `test_decision_table_pricing[DT-R3-staff-none]` |
| [DEF-02](DEF-02-coupon-order.md) | Coupon applied before customer discount | Medium | Medium | `test_decision_table_pricing[DT-R5-student-welcome5]` |
| [DEF-03](DEF-03-bulk20-threshold.md) | BULK20 rejects subtotal exactly 200.00 | Low | Medium | `test_bva_bulk20_threshold_exact_200_is_eligible` |
| [DEF-04](DEF-04-shipping-threshold.md) | Free shipping missing at exactly 100.00 | Low | High | `test_bva_shipping_threshold_exact_100_is_free` |
| [DEF-05](DEF-05-welcome5-reuse.md) | WELCOME5 can be reused by same customer | High | Medium | `test_r3_welcome5_only_once_per_customer` |
| [DEF-06](DEF-06-quantity-50.md) | Quantity 50 wrongly rejected | Medium | Low | `test_bva_quantity_boundaries[BVA-qty-50-valid-upper]` |
| [DEF-07](DEF-07-no-refund.md) | Paid order cancelled without refund | High | High | `test_st_paid_to_cancelled_calls_refund` |
| [DEF-08](DEF-08-cancel-shipped.md) | SHIPPED order can be cancelled | High | Medium | `test_st_cancel_from_shipped_is_invalid` |
| [DEF-09](DEF-09-single-unit-stock.md) | Single-unit out-of-stock not blocked | High | Low | `test_pay_single_out_of_stock_item_is_rejected` |

Severity measures impact; priority measures fix urgency. They are assigned
independently, which is why DEF-04 (low severity, high priority) and DEF-09
(high severity, low priority) intentionally differ.

Static-analysis findings and the triage/RCA are in
[`docs/static-analysis.md`](../docs/static-analysis.md).
