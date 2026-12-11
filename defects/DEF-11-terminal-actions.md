# DEF-11: Terminal orders keep Pay and Cancel enabled in the UI

| Field | Value |
|-------|-------|
| ID | DEF-11 |
| Rule | R5 (order states and cancellation) |
| Component | `ui/index.html` - `show`, `act`, action button handlers |
| Status | Open (reported, not fixed) |
| Severity | Low |
| Priority | Medium |

## Environment

CampusShop (Flask) at commit `a2d7026`; Windows; Python 3.14.3; `/ui` served by
the application started in `exploratory/session_probe.py`; headless Chromium via
Playwright at 1280x800.

## Steps to reproduce

1. Run `.venv\Scripts\python.exe exploratory\session_probe.py`.
2. Open `/ui`, select `NOTEBOOK`, enter quantity 1, and create the order.
3. Pay the order, then cancel it. The status becomes `CANCELLED`.
4. Inspect the Pay and Cancel buttons, then click Pay again.

## Expected result

`CANCELLED` is terminal. Pay and Cancel should be disabled or hidden, and the
user should see the final status without being able to submit another action.
No request should be sent by a terminal order's action controls.

## Actual result

Both buttons remain visible and enabled:

```json
"button_state": {
  "payDisabled": false,
  "cancelDisabled": false,
  "payVisible": true,
  "cancelVisible": true
}
```

Clicking Pay sends `POST /orders/ORD-1004/pay`, which returns HTTP 409, and the
UI displays `Error 409`. The order was already cancelled and no data changed.

## Evidence

[`reports/exploratory/session-probes.json`](../reports/exploratory/session-probes.json)
contains `status_after_cancel: "CANCELLED"`, the button state above, and
`message: "Error 409"`. The rendered state is captured in
[`reports/exploratory/terminal-cancelled.png`](../reports/exploratory/terminal-cancelled.png).

## Root cause

`show(order)` updates the order id, status and total but never derives the
available actions from `order.status`. The Pay and Cancel handlers remain bound,
so the UI offers transitions that the API correctly rejects.

## Severity justification

**Low.** The API prevents an illegal transition and no data is corrupted. The
impact is a confusing error and unnecessary requests after an order has reached
a terminal state.

## Priority justification

**Medium.** The defect affects every delivered or cancelled order, is easy to
fix, and undermines confidence in the state display. It is less urgent than the
payment, refund and stock defects.

## Suggested fix

Render actions from the order status: show Pay only for `CREATED`, Cancel only
for `CREATED` and `PAID`, and hide or disable both for `SHIPPED`, `DELIVERED`
and `CANCELLED`. Update the panel after each successful action. Not applied;
defect retained.

## Reproducer

`exploratory/session_probe.py` (UI scenario). This exploratory defect is not
represented by a strict-xfail test, so it does not change the automated suite
counts.
