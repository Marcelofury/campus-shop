# CampusShop Integration Plan (Task 5)

This document defines the integration order, stubs, drivers and the REST API /
contract integration tests for CampusShop. The module dependency graph is in
`docs/dependency-graph.md` (the repository ships the graph as Markdown).

```
app.py      -> service.py, errors.py
service.py  -> pricing.py, coupons.py, gateways.py, models.py, errors.py
models.py   -> pricing.py
gateways.py -> errors.py
pricing.py  -> (none)
coupons.py  -> (none)
errors.py   -> (none)
```

## 1. Integration strategy

**Chosen strategy: bottom-up (incremental).**

**Justification against big-bang.** Big-bang integration wires `app`,
`OrderService`, `PricingCalculator`, `CouponRepository`, the gateways and the
model at once. CampusShop contains deliberately seeded defects in pricing,
state transitions and access control; with big-bang any failure is ambiguous and
hard to localise. Bottom-up integrates and verifies each leaf first, then the
orchestrator, then the REST layer, so a failure points at the layer just added.
It also reuses the unit/white-box work from Tasks 2–4 (the leaves are already
covered), and the graph is a shallow tree with a single orchestrator
(`OrderService`), which suits bottom-up.

## 2. Integration steps, stubs and drivers

| Step | Integrated (real) | Depends on | Stubs / doubles | Driver | Verifies |
|------|-------------------|------------|-----------------|--------|----------|
| 1 | `errors`, `pricing` | — | none | pytest unit tests | leaf logic (Tasks 2–3) |
| 2 | `coupons` (`CouponRepository`, SQLite in-memory) | — | none | pytest | coupon lookup/usage persistence |
| 3 | `models` + `pricing` | `pricing` | none | pytest | order/pricing data shape |
| 4 | `gateways` (`InMemoryInventory`) | `errors` | none | pytest | catalogue and stock behaviour |
| 5 | `service.OrderService` + real `pricing`, `coupons`, `models`, `InMemoryInventory` | steps 1–4 | **PaymentGateway double** (control charge/decline/timeout/refund) | pytest calling `OrderService` | orchestration, stock, state, pricing |
| 6 | `app` (Flask REST) + real `OrderService` and components | step 5 | **PaymentGateway double** only for failure scenarios | Flask `test_client()` | routing, JSON, status codes, auth, lifecycle |
| 7 | `/ui` system smoke | full app | none | browser automation (Task 6) | system wiring |

Only one collaborator needs a double: the external **PaymentGateway**, because
the real `SimulatedPaymentGateway` cannot force a timeout and its charges/refunds
must be observed. The inventory is the real `InMemoryInventory`; the coupon store
is the real in-memory repository. The **driver** is pytest at steps 1–5 and the
Flask test client at step 6.

## 3. REST API integration tests

Location: `tests/integration/test_api_integration.py` (16 tests). They use the
real application, service, inventory and coupon store through the HTTP layer, and
`tests/integration/conftest.py` injects a controllable gateway for failure cases.

| # | Test | Covers |
|---|------|--------|
| 1 | `test_create_order_returns_201` | create + response schema |
| 2 | `test_get_order_returns_created_order` | retrieval |
| 3 | `test_pay_order_transitions_to_paid` | pay, payment_ref set |
| 4 | `test_ship_paid_order` | PAID → SHIPPED |
| 5 | `test_full_lifecycle_to_delivered` | CREATED→PAID→SHIPPED→DELIVERED |
| 6 | `test_cancel_created_order` | CREATED → CANCELLED |
| 7 | `test_invalid_body_returns_400` | validation error |
| 8 | `test_unknown_coupon_returns_400` | validation error |
| 9 | `test_missing_auth_header_returns_401` | authentication |
| 10 | `test_get_unknown_order_returns_404` | not found |
| 11 | `test_ship_before_pay_returns_409` | invalid transition |
| 12 | `test_double_pay_returns_409` | invalid transition |
| 13 | `test_payment_timeout_returns_504_and_order_stays_created` | **gateway timeout** |
| 14 | `test_payment_declined_returns_402_and_order_stays_created` | **gateway decline** |

(Numbering of the file also includes the two contract tests described below for
a total of 16 across `tests/integration/`.)

**Note on auth:** the README states every request requires `X-Customer-Id`, but
`GET /products` does not enforce it (returns 200 without the header). The 401 test
therefore targets an order endpoint, which does enforce the header. The
`/products` behaviour is recorded as a defect for Task 8 rather than relied on
here.

## 4. Contract test

Location: `tests/integration/test_contract_get_order.py`.

A consumer-driven schema contract for `GET /orders/{id}` is encoded in
`validate_order(...)`, which asserts the required fields and types:

- top level: `id`, `customer_id`, `customer_type`, `items`, `coupon`, `pricing`,
  `status`, `payment_ref`;
- `pricing`: `subtotal`, `customer_discount`, `coupon_discount`, `shipping`,
  `total` (all numeric).

| Test | Expectation |
|------|-------------|
| `test_contract_get_order_matches_consumer_schema` | valid payload passes the contract |
| `test_contract_fails_when_field_is_renamed` | renaming `status` → `state` makes validation **fail** (the contract detects the breaking change) |

The second test passes precisely because it asserts the contract rejects the
renamed field, demonstrating the contract guards the consumer.

## 5. How to run

```bash
python -m pytest tests/integration -v
```

Result: **16 passed** (`tests/integration`), ruff clean.
