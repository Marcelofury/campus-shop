# CampusShop

A small REST service for a university merchandise store, submitted for the
Software Quality and Testing practical examination. The production code in
`src/` is unchanged except for the additive R7 loyalty implementation; known
defects are reported, not fixed.

**Submission status:** Tasks 1-12 complete. The final summary and release
recommendation are in [`docs/final-report.md`](docs/final-report.md).

## Setup

```bash
python -m venv .venv
source .venv/bin/activate          # Windows: .venv\Scripts\activate
pip install -r requirements-dev.txt
pytest                             # the two smoke tests should pass
python -m campusshop               # serves on http://127.0.0.1:5000  (UI at /ui)
```

Python 3.10 or newer is required.

## Layout

| Path | Purpose |
|------|---------|
| `src/campusshop/` | Production code (read-only except the additive R7 work) |
| `ui/index.html` | Minimal web UI, served at `/ui` |
| `tests/` | Layer-scoped suites: `unit/`, `blackbox/`, `whitebox/`, `integration/`, `e2e/` |
| `docs/` | Written deliverables, including the [final report](docs/final-report.md) |
| `defects/` | DEF-01 to DEF-11 reports and the [defect index](defects/README.md) |
| `reports/` | Test, coverage, mutation, security and exploratory evidence |
| `perf/`, `exploratory/` | Load-test assets and the Task 11 exploratory probe |
| `.github/workflows/ci.yml` | Lint, test and coverage quality gate |

## Deliverables and evidence

| Task | Main deliverable | Supporting evidence |
|------|------------------|---------------------|
| 1 | [`docs/test-plan.md`](docs/test-plan.md) | Risk table, entry/exit criteria |
| 2 | [`docs/blackbox-design.md`](docs/blackbox-design.md) | `tests/blackbox/` |
| 3 | [`docs/whitebox.md`](docs/whitebox.md) | `tests/whitebox/`, `reports/coverage/` |
| 4 | [`docs/tdd-and-doubles.md`](docs/tdd-and-doubles.md) | `tests/unit/`, R7 source and RED/GREEN/REFACTOR commits |
| 5 | [`docs/integration-plan.md`](docs/integration-plan.md) | `tests/integration/`, `tests/e2e/` |
| 6 | [`docs/automation.md`](docs/automation.md) | `.github/workflows/ci.yml` |
| 7 | [`docs/adequacy.md`](docs/adequacy.md) | `reports/mutation/` |
| 8 | [`defects/README.md`](defects/README.md), [`docs/static-analysis.md`](docs/static-analysis.md) | Defect reports and `reports/static-analysis/` |
| 9 | [`docs/performance.md`](docs/performance.md) | `perf/`, `reports/perf/` |
| 10 | [`docs/security.md`](docs/security.md), [`docs/usability.md`](docs/usability.md) | `reports/security/`, `reports/usability/` |
| 11 | [`docs/exploratory-session.md`](docs/exploratory-session.md), [`docs/ml-testing-note.md`](docs/ml-testing-note.md) | `exploratory/`, `reports/exploratory/` |
| 12 | [`docs/final-report.md`](docs/final-report.md) | Traceability, release decision and Integrity Statement |

Current automated status: **90 passed, 14 expected failures, 0 failed**, with
**93.82%** coverage and a **78.79%** mutation score. All 11 reported defects are
open by design.

## API

Every request needs an `X-Customer-Id` header (missing header gives 401). Responses are JSON.

| Method and path | Description | Success | Errors |
|-----------------|-------------|---------|--------|
| `GET /health` | Liveness check | 200 | |
| `GET /products` | Catalogue with price and stock | 200 | |
| `POST /orders` | Create an order | 201 | 400 |
| `GET /orders/{id}` | Fetch an order. Only its owner may see it. | 200 | 404 |
| `POST /orders/{id}/pay` | Pay a `CREATED` order | 200 | 402, 404, 409, 504 |
| `POST /orders/{id}/cancel` | Cancel an order | 200 | 404, 409 |
| `POST /orders/{id}/ship` | Back-office: mark as shipped | 200 | 404, 409 |
| `POST /orders/{id}/deliver` | Back-office: mark as delivered | 200 | 404, 409 |

Ship and deliver are back-office endpoints and have no ownership check in this build.

Create-order body:

```json
{
  "customer_type": "STUDENT",
  "items": [{"sku": "MUG", "quantity": 2}, {"sku": "TSHIRT", "quantity": 1}],
  "coupon": "WELCOME5"
}
```

`coupon` is optional. Catalogue SKUs: `NOTEBOOK`, `MUG`, `CAP`, `TSHIRT`, `HOODIE`. The simulated payment gateway declines any charge above 500.00 (HTTP 402).

## Business rules

| ID | Rule |
|----|------|
| R1 | Each line item quantity must be between 1 and 50 inclusive. An order has between 1 and 20 line items. |
| R2 | Customer types are `GUEST`, `STUDENT`, `STAFF`. Students get 10% off the subtotal, staff 15%, guests none. |
| R3 | `WELCOME5`: flat 5.00 off, once per customer. `BULK20`: 20% off, only when the subtotal is at least 200.00. One coupon per order; coupons apply after the customer-type discount. |
| R4 | Shipping is free when the discounted total is 100.00 or more, or the customer is `STAFF`. Otherwise it is 7.50. |
| R5 | States: `CREATED`, `PAID`, `SHIPPED`, `DELIVERED`, `CANCELLED`. Cancellation is allowed only from `CREATED` and `PAID`. Cancelling a `PAID` order refunds the payment through the PaymentGateway. |
| R6 | An order cannot be paid if any item is out of stock at payment time. |
| R7 | (New, for Task 4.) Students with a `@stud.campus.edu` customer ID and 5 or more items get an extra 2% loyalty discount, after the student discount and before coupons. |

R7 was implemented test-first in Task 4; see
[`docs/tdd-and-doubles.md`](docs/tdd-and-doubles.md) and
[`tests/unit/test_loyalty_r7.py`](tests/unit/test_loyalty_r7.py).
