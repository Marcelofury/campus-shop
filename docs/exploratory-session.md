# Exploratory Testing Session - CampusShop

**Date:** 2026-12-11  
**Session:** one 60-minute timeboxed session  
**Charter owner:** QA engineer  
**Build:** `a2d7026` (Task 10 complete)  
**Environment:** local Flask application, default in-memory catalogue, ephemeral
port; API calls with `requests`, UI with Playwright/Chromium; Windows, Python
3.14.3.  
**Evidence:** [`exploratory/session_probe.py`](../exploratory/session_probe.py),
[`reports/exploratory/session-probes.json`](../reports/exploratory/session-probes.json),
[`reports/exploratory/terminal-cancelled.png`](../reports/exploratory/terminal-cancelled.png).

## Charter

**Mission:** Explore the CampusShop order journey, pricing and stock controls
for 60 minutes to find ways a customer can obtain goods or prices they should
not, or reach a state the UI cannot safely recover from.

**Areas:** `/ui` order form and action panel; `POST /orders` and lifecycle
endpoints; pricing and coupon edges; inventory at payment; terminal states and
error handling.

**Tactics:** feature tour, data tour, boundary tour, state tour and API tour;
SFDPOT; follow-the-money and follow-the-stock; duplicate and variation
heuristics; risk-based prioritisation from the test plan.

**Out of scope:** deep performance/security re-testing (covered by Tasks 9-10),
production infrastructure and any change to `src/`.

**Risk focus:** overselling (R6), coupon eligibility and flat-discount edges
(R3), and terminal-state UI behaviour (R5).

## Session notes

Timestamps are elapsed from the session start. Test design and setup were kept
separate from execution and defect investigation.

| Elapsed | Activity | Notes |
|---------|----------|-------|
| T+00:00-00:10 | **Test design and setup** | Reviewed R1-R7, the test plan, the existing defect index and the Task 9-10 reports. Chose three charters: duplicate SKU lines, coupon/subtotal edges, and terminal-state UI. Selected CAP (stock 0), NOTEBOOK (stock 500) and an isolated NOTEBOOK catalogue (stock 5). Confirmed the 20-line and quantity limits. Wrote the probe to run the live app and capture JSON/screenshot evidence. |
| T+00:10-00:20 | **UI feature and state tour** | Created a NOTEBOOK order (4.00 + 7.50 shipping = 11.50), paid it, then cancelled it. Status displayed `PAID` then `CANCELLED` correctly. However, Pay and Cancel were still visible and enabled after cancellation. Clicking Pay produced `Error 409`; no data changed. Captured `terminal-cancelled.png`. |
| T+00:20-00:30 | **Pricing and coupon data tour** | `BULK20` on a 4.00 subtotal returned `201`, recorded the coupon, gave 0.00 discount and charged 11.50. The coupon was still marked used. `WELCOME5` on 4.00 gave a 5.00 coupon discount and a 7.50 total after shipping; the negative running total was clamped to zero. Both behaviours are specification-ambiguous rather than clear failures; recorded as questions. |
| T+00:30-00:40 | **Inventory and duplicate-line tour** | Twenty duplicate `CAP` lines of quantity 1 against CAP stock 0 were accepted and paid; CAP stock became -20 and the total was 240.00. To separate this from the known quantity-1 stock bypass (DEF-09), repeated with twenty `NOTEBOOK` lines of quantity 2 against stock 5: order `201`, pay `200`, stock 5 -> **-35**, total 160.00. This is a new aggregate-stock defect. |
| T+00:40-00:47 | **Access and error spot checks** | Re-ran a few Task 10 checks to see whether duplicate/terminal variations exposed anything new. Ownership and coupon-injection findings were unchanged (already reported in Task 10). Delivered orders correctly reject Pay and Cancel at the API; the UI action panel still does not reflect terminal states. |
| T+00:47-00:50 | **Execution wrap-up** | Saved the machine-readable results and screenshot; confirmed the probe is deterministic across two consecutive runs within the session. |
| T+00:50-01:00 | **Bug investigation and triage** | Re-read `OrderService.pay`: stock is checked and reduced per line, with no aggregation by SKU; the isolated quantity-2 case passes every per-line check. Re-read `ui/index.html`: `show()` changes text only and never disables actions. Classified DEF-10 as High/High and DEF-11 as Low/Medium, wrote the defect reports, and recorded questions and follow-up ideas. |

**Time split:** test design and setup 10 minutes; execution 40 minutes; bug
investigation and triage 10 minutes.

## New bugs

| ID | Title | Severity | Priority | Evidence |
|----|-------|----------|----------|----------|
| [DEF-10](../defects/DEF-10-duplicate-line-stock.md) | Duplicate line items bypass the aggregate stock check | High | High | Twenty NOTEBOOK lines of quantity 2 against stock 5: order 201, pay 200, stock -35. |
| [DEF-11](../defects/DEF-11-terminal-actions.md) | Terminal orders keep Pay and Cancel enabled in the UI | Low | Medium | After `CANCELLED`, both buttons remain enabled; Pay shows `Error 409`. |

**Known issue observed, not re-reported:** the default CAP scenario also
involves DEF-09 (quantity-1 stock guard bypass). DEF-10 is independent: the
isolated quantity-2 scenario needs no DEF-09 bypass and still drives stock
negative.

## Questions

1. **BULK20 below the threshold:** should the API reject an ineligible BULK20
   coupon, or accept it as a no-op? It currently returns `201`, records the
   coupon and marks it used while applying no discount. The specification says
   the coupon gives 20% "only when the subtotal is at least 200.00"; it does not
   say whether the request should fail.
2. **WELCOME5 on a small basket:** when the flat 5.00 exceeds the subtotal,
   should the discount be capped at the subtotal (current clamp) or applied
   against subtotal plus shipping? Current total for a 4.00 basket is 7.50
   (shipping only).
3. **Duplicate SKU lines:** should the API merge duplicate lines, reject them,
   or allow them but aggregate for stock? The current maximum is 20 lines and
   duplicates are accepted.
4. **Stock timing:** should stock be reserved at order creation instead of
   checked only at payment? This would change the customer experience when
   baskets compete for the last units.
5. **Terminal-state controls:** should Pay/Cancel be hidden or merely disabled
   after `CANCELLED`/`DELIVERED`, and should the panel show a final-state
   message instead of an error?

## Ideas

- Aggregate quantities by SKU before the payment stock check and decrement once
  per SKU; reject before charging.
- Add invariants/property tests: stock never negative, aggregate ordered units
  never exceed stock at payment, and totals never negative.
- Add contract tests for duplicate lines and terminal states, not just the
  happy path.
- Derive UI actions from order status and update the panel after every action;
  add Playwright coverage for every terminal state.
- Validate coupon eligibility explicitly and return a clear error, or document
  the no-op behaviour if that is intended.
- Consider stock availability in the product selector and an idempotency key
  for order creation/payment to reduce duplicate submissions.
- Record an order status history/audit trail for support and future
  state-transition debugging.

## Outcome and residual risk

The charter was covered and the session produced two new reproducible defects,
two business questions and a short list of improvement ideas. The most important
new risk is inventory corruption through duplicate SKU lines, which is not
covered by the existing xfail suite because it is an aggregate-input case. The
session did not deeply investigate concurrency, mobile/responsive behaviour,
localisation, or the real payment provider; those remain residual risks.
