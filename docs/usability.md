# Usability and Accessibility Testing (Task 10)

## 1. Scope and method

The target is the single-page CampusShop UI served at `/ui` (application code
unchanged since `ef75bc1`). The evaluation combines a lightweight heuristic
inspection with a scripted Playwright walk-through and one automated
accessibility check. The walk-through records the actual behaviour of the page
instead of relying only on reading the source.

| Item | Value |
|------|-------|
| Page | `ui/index.html`, served at `/ui` |
| Browser | Chromium via Playwright, headless |
| Desktop viewport | 1280 x 800 |
| Mobile emulation | 375 x 812, touch, device scale factor 2 |
| Accessibility engine | axe-core 4.10.2 (WCAG 2.0/2.1/2.2 A/AA + best-practice) |
| Runner | `usability/ui_audit.py` |

The script starts and stops the app, loads the catalogue, runs axe, captures
desktop/mobile screenshots, submits invalid input, double-clicks the order
button, and cancels an order. The observations in this document come from
`reports/usability/audit-summary.json` and `axe-summary.txt`.

## 2. Heuristic evaluation

Severity uses Nielsen's 0-4 scale: **0** = not a problem, **1** = cosmetic,
**2** = minor, **3** = major, **4** = usability catastrophe. A severity of 3
means a user can lose work, create duplicate orders, or cannot understand how to
recover without support.

| # | Nielsen heuristic | Finding and evidence | Severity | Recommendation |
|---|-------------------|----------------------|----------|----------------|
| 1 | Visibility of system status | No busy state, spinner or disabled submit. A double click sent two `POST /orders` requests and both returned 201, creating two orders. The order panel shows only a total, not subtotal/discount/shipping. Status and error changes are visual only (`aria-live` count is 0). | 3 | Disable the button and show progress while a request is in flight; show the price breakdown; announce changes with `role="status"`. |
| 2 | Match between system and the real world | "Customer ID" is an internal identifier (default `alice`); products are shown as SKU codes; the primary action is labelled just "Order". Customer types and coupon rules are not explained in the page. | 2 | Use user-facing labels ("Customer reference", "Place order"), show product names, and add short rule hints. |
| 3 | User control and freedom | "Cancel" immediately changes `CREATED` to `CANCELLED`; the run recorded no confirmation dialog (`dialogs: []`). There is no undo and no way to clear/reset the form or dismiss the order panel. | 3 | Add a confirmation step and an explicit reset/close action; if possible support undo. |
| 4 | Consistency and standards | The coupon field uses a placeholder only, while the other fields have visible labels. Errors are bare "Error 400" regardless of the cause. Pay and Cancel are visually equal in weight. | 2 | Give every field a visible label, use consistent error patterns, and style the primary/secondary actions differently. |
| 5 | Help users recognize, diagnose, and recover from errors | An invalid quantity of 0 and an unknown coupon both produced exactly `Error 400`; the page does not say which field failed or how to fix it. The input remains populated after the error. | 3 | Return specific messages ("Quantity must be between 1 and 50", "Coupon not recognised"), highlight the field, and keep the user's input. |
| 6 | Error prevention | Quantity has no `min`, `max` or `step`; the coupon is not checked before submission; there is no confirmation before Cancel; double submission is possible. | 3 | Constrain the quantity input, validate the coupon inline, confirm destructive actions, and lock the submit while pending. |
| 7 | Recognition rather than recall | The page does not show subtotal, customer discount, coupon discount or shipping, and does not explain coupon/shipping rules. Users must remember the rules or calculate the total themselves. | 2 | Show a line-by-line price breakdown and contextual hints for coupons and shipping. |
| 8 | Aesthetic and minimalist design | The page is clean and minimal, but the body/label colour is low contrast, the form is one long ungrouped column, and the order actions lack hierarchy. | 2 | Darken the text, group related fields, and separate order summary/actions visually. |
| 9 | Help and documentation | No help text, FAQ or link explains customer types, coupon rules, shipping thresholds, cancellation or refunds. | 2 | Add concise inline help or a linked help page. |
| 10 | Accessibility (cross-cutting) | No viewport meta (mobile layout is 981 px wide on a 375 px screen), no main landmark, no visible coupon label, no live-region announcement. Details in Section 3. | 3 | Apply the fixes in Section 3; validate with axe and a screen reader. |

The mobile result is particularly visible: with no `<meta name="viewport">`,
the browser used a 980/981 px layout viewport on a 375 px screen
(`innerWidth=981`, `clientWidth=980`, `screenWidth=375`). The page is technically
not broken, but it is scaled down and hard to read and tap.

## 3. Automated accessibility check

`usability/ui_audit.py` ran axe-core 4.10.2 against the loaded desktop page. It
reported **3 violations, 17 passes and 72 inapplicable rules**. The two issues
requested by the task are the contrast failure and the missing main landmark;
the third violation is the related `region` rule.

### Issue 1 - insufficient colour contrast (serious, WCAG 2 AA)

Axe flagged four labels:

- `label[for="customer-id"]`
- `label[for="customer-type"]`
- `label[for="sku"]`
- `label[for="quantity"]`

The computed contrast is **3.54:1** (`#888888` on `#ffffff`, 16 px normal
weight). WCAG 1.4.3 AA requires 4.5:1 for normal-size text, so the form labels
are below the threshold. The same body colour is used for other text, so the
problem is not limited to the four nodes axe could measure.

**Fix:** darken the text colour (for example `#555` or `#595959`) and re-run axe
until the ratio is at least 4.5:1. This is a low-risk CSS-only change.

### Issue 2 - document has no main landmark (moderate, best practice)

Axe reported `landmark-one-main`: the document has no `<main>` (or
`role="main"`) landmark. The companion `region` rule also reported that the
heading, labels, inputs and buttons are not contained by landmarks.

**Fix:** wrap the page content in `<main>` and add header/footer landmarks where
appropriate. Screen-reader and keyboard users can then jump directly to the main
content.

### Other accessibility findings from the walk-through

These were not raised by axe but were confirmed by the script and manual
inspection:

- **No viewport meta.** `viewportMeta` is `null`; mobile emulation produced a
  981 px layout viewport on a 375 px screen. Add
  `<meta name="viewport" content="width=device-width, initial-scale=1">`.
- **Coupon field has no visible label.** `#coupon` has `labels: 0`,
  `ariaLabel: null` and only `placeholder="Coupon"`. The placeholder gives a
  fallback name, which is why axe did not raise its label rule, but a visible
  label is still needed for consistency and for users who lose the placeholder
  after typing.
- **No live region.** The page has no `aria-live` region. Order status and error
  messages are only visual, so screen-reader users are not told that a request
  succeeded or failed. Put `role="status"`/`aria-live="polite"` on the message
  and status elements.

### Evidence and screenshots

The run captured the following files in `reports/usability/`:

| File | Content |
|------|---------|
| `desktop.png` | Desktop layout (1280 x 800) |
| `mobile.png` | Mobile emulation (375 x 812) showing the scaled-down layout |
| `error-invalid-quantity.png` | Quantity 0 -> `Error 400` |
| `cancelled-order.png` | Order cancelled immediately, with no confirmation |
| `axe.json` | Full axe result with nodes and failure summaries |
| `axe-summary.txt` | Human-readable violation and manual observation summary |
| `audit-summary.json` | Structured metrics used in this report |

## 4. Findings summary and priority

| Priority | Finding | Heuristic | Severity |
|----------|---------|-----------|----------|
| High | Generic `Error 400` for every validation failure | 5 | 3 |
| High | Cancel is immediate and irreversible | 3 | 3 |
| High | No loading lock; double click creates two orders | 1, 6 | 3 |
| High | Mobile page has no viewport meta and is scaled down | 10 | 3 |
| High | Colour contrast 3.54:1 fails WCAG AA | 10 | 3 |
| Medium | No visible coupon label; placeholder only | 4, 10 | 2 |
| Medium | No price breakdown or rule hints | 1, 7 | 2 |
| Medium | No main landmark / content outside landmarks | 10 | 2 |
| Medium | Status and errors are not announced | 1, 10 | 2 |
| Low | Internal identifiers and ambiguous "Order" label | 2 | 2 |
| Low | Minimal help/documentation | 9 | 2 |
| Low | Aesthetic grouping and hierarchy | 8 | 2 |

The first fixes to make are the error messages, the cancellation confirmation,
the submit lock, the viewport meta and the contrast. They are all small,
front-end-only changes and they address the highest-severity findings. The
coupon label, price breakdown, landmarks and live region are medium-effort
improvements that also make the page easier to test and support.

## 5. Limitations

- This is a single-evaluator heuristic review, not a usability test with real
  users or a think-aloud protocol. Severity ratings are judgement calls.
- The UI has one page, so cross-page consistency (navigation, breadcrumbs,
  account screens) could not be evaluated.
- axe-core checks rule-based accessibility only; it cannot judge whether the
  wording, flow or business rules make sense.
- Mobile testing used Chromium device emulation, not a physical phone or a real
  screen reader (NVDA/JAWS/VoiceOver).
- `landmark-one-main` and `region` are best-practice rules, not WCAG A/AA
  failures; the contrast issue is a WCAG 2 AA failure.
- No task-completion time, error rate or SUS score was collected; those metrics
  would require a moderated study.

## 6. Reproduction

```powershell
.venv\Scripts\python.exe usability\ui_audit.py
```

Playwright Chromium must be installed (`playwright install chromium` if it is
missing). The first run downloads axe-core 4.10.2 from jsDelivr and caches it in
the temporary directory; later runs reuse the cached file. The script starts its
own server on an ephemeral port and overwrites the artifacts in
`reports/usability/`.
