# CampusShop (exam starter repository)

A small REST service for a university merchandise store. This is the system under test for the Software Quality and Testing practical examination.

**Do not change anything in `src/` except where Task 4 allows. Report defects; do not fix them.**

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
| `src/campusshop/` | Production code |
| `ui/index.html` | Minimal web UI, served at `/ui` |
| `tests/` | Put your tests in `unit/`, `blackbox/`, `whitebox/`, `integration/`, `e2e/` |
| `docs/` | Your written deliverables; `dependency-graph.md` is provided |
| `reports/`, `defects/`, `perf/` | Evidence, defect reports, load-test scripts |
| `.github/workflows/ci.yml` | Starter pipeline (runs `pytest` only; extend it in Task 6) |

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

Rule R7 is intentionally **not implemented**. Implement it test-first in Task 4.
