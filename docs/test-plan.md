# CampusShop Test Plan (Task 1)

## 1. Scope and objectives

**System under test (SUT):** CampusShop, a Python/Flask REST order service with a minimal web UI (`/ui`). It exposes order creation, retrieval, payment, shipping, delivery and cancellation, and depends on injected `PaymentGateway`, `InventoryService` and a coupon repository.

**In scope**

- REST API (`/orders`, lifecycle endpoints) and the UI.
- `OrderService`, `PricingCalculator`, `CouponRepository` and the injected gateways (via test doubles).
- Business rules R1–R7, including the new R7 loyalty discount.
- Functional testing plus non-functional testing: performance, security, usability/accessibility, maintainability (static analysis, mutation).

**Out of scope**

- The real payment provider, real inventory system and production infrastructure.
- Modifying production code in `src/`, except the additive change explicitly permitted for R7 (Task 4). Defects are reported, not fixed.
- Any system other than the local instance for performance and security testing.

**Objectives**

1. Verify each business rule R1–R7 with documented, reproducible evidence.
2. Find and characterise the deliberately seeded defects.
3. Achieve the coverage, mutation and automation targets, and enforce them through CI.
4. Produce a traceable, defensible release recommendation.

## 2. What "quality" means for CampusShop

Quality is defined from more than one viewpoint so that testing covers both the artefact and the experience:

- **Product-based quality** — conformance to the specification and internal soundness: every rule R1–R7 is implemented as written, totals are exact to the cent, state transitions are legal, and the code is covered by effective tests (branch coverage, mutation score). A product is high quality here if it is defect-free with respect to the requirements.
- **User-based quality** — fitness for use from the shopper's and back-office user's perspective: orders are priced correctly and predictably, the life cycle behaves as the customer expects, the service is responsive under load, the UI is usable and accessible, and customers cannot see or alter each other's orders.
- **Manufacturing/process-based quality** (supporting view) — the service is built and released consistently: static analysis is clean or triaged, and the CI quality gate reliably blocks regressions.

These views can conflict (e.g. high coverage does not imply correct behaviour), so evidence is weighed across all three rather than relying on a single metric.

## 3. Test levels and test types

| Level | Targets | Main techniques |
|-------|---------|-----------------|
| Unit | `PricingCalculator.calculate_total`, `OrderService` methods in isolation, R7 loyalty logic | EP/BVA, branch coverage, test doubles (stub, mock, spy, fake), TDD |
| Integration | `OrderService` with real coupon repo/inventory and mocked gateway; REST layer via Flask test client | Decision tables, state transitions, contract/schema tests, failure injection |
| System | Full HTTP order life cycle and `/ui` end-to-end journeys | State transition and scenario tests, Page Object Model, load/stress tests |
| Acceptance | Rules R1–R7 expressed as stakeholder-facing examples and the release recommendation | Rule traceability, exploratory session |

**Functional types:** functional correctness, boundary and equivalence testing, decision-table pricing, state-transition testing, contract/schema testing, defect reproduction.

**Non-functional types:** performance (load, stress, soak design), security (OWASP Top 10 checks, DAST), usability and accessibility (heuristics, axe/Lighthouse), maintainability (static analysis, mutation testing).

## 4. Risk table

| # | Risk | Likelihood | Impact | Mitigating test activity |
|---|------|-----------|--------|--------------------------|
| R-1 | Pricing miscalculation (discounts, coupons, shipping) | High | High | EP/BVA, decision-table tests on R2–R4, unit tests on `PricingCalculator` |
| R-2 | Illegal order state transitions or missing refund on cancellation | Medium | High | State-transition tests for R5 plus mock verification of `PaymentGateway.refund` |
| R-3 | Selling out-of-stock items (oversell) | Medium | High | Integration tests with a controllable fake inventory, R6 tests |
| R-4 | Broken access control / customer reads another's order | Medium | High | Security tests for ownership and authentication, DAST scan |
| R-5 | Injection through the coupon field | Medium | High | Malicious coupon tests, DAST, static analysis (Bandit) |
| R-6 | Undetected regressions because the pipeline does not fail | Medium | Medium | CI gate that fails below 80% coverage or on any failing test; demonstrated red then green run |
| R-7 | Poor performance / saturation under load | Low | Medium | Locust load and stress tests measuring p50/p95/p99, throughput and error rate |
| R-8 | Usability and accessibility problems in the UI | Medium | Low | Nielsen heuristic evaluation and one automated accessibility check |

## 5. Entry and exit criteria

**Entry criteria**

- Repository checked out; virtual environment created and `requirements-dev.txt` installed.
- Smoke tests pass and the app starts locally on `127.0.0.1:5000`.
- Rules R1–R7 and the dependency graph are understood and documented.

**Exit criteria**

- All planned suites implemented and executed (unit, blackbox, whitebox, integration, E2E).
- Line coverage ≥ 80% (CI gate), with branch/condition gaps explained.
- Mutation score recorded, survived mutants analysed, at least three killed.
- All found defects reported with evidence; static-analysis findings triaged.
- Performance, security and usability evidence captured.
- Traceability matrix R1–R7 complete and the final report produced; CI green.

## 6. Tools and environment

| Purpose | Tool |
|---------|------|
| Test framework / runner | pytest 8, pytest-cov |
| Lint / static analysis | ruff, bandit |
| Mutation testing | mutmut (<3) |
| Performance / load | Locust |
| E2E UI automation | Playwright (Page Object Model) |
| CI/CD | GitHub Actions |
| Security DAST | OWASP ZAP baseline (local only) |
| Accessibility | axe / Lighthouse |

**Environment:** local development machine; Python 3.12 in CI (3.10+ locally), Flask dev server bound to `127.0.0.1:5000`, in-memory SQLite coupon store, simulated payment and inventory gateways. Performance and security tools target only the local instance.

## 7. Test life cycle

The effort follows the standard stages, run continuously across the seven days:

1. **Planning** — this plan, scope, risks, criteria (Day 1).
2. **Analysis and design** — black-box, white-box and state designs (Days 1–3).
3. **Implementation** — automated tests, doubles, R7 TDD, automation (Days 2–4).
4. **Execution** — run suites, CI, load and security scans (Days 3–6).
5. **Evaluation and reporting** — coverage, mutation, defect reports, traceability, release decision (Days 5–7).
6. **Closure** — final report and PDF submission (Day 7).

Progress is recorded through at least one meaningful commit per day, mirroring these stages.
