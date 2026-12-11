# CampusShop Final Report, Traceability and Release Recommendation

**Assessment:** Software Quality and Testing practical examination  
**Build:** `main` after Task 11 (`1c79315`)  
**Scope:** business rules R1-R7 plus the automated and non-functional evidence in this repository.

## 1. Traceability matrix

| Rule | What is covered | Primary tests | Outcome |
|------|-----------------|---------------|---------|
| R1 | Quantity 1-50 inclusive; 1-20 line items | `tests/blackbox/test_ep_bva_r1_quantity.py` (quantity EP/BVA, line-count BVA); `test_twenty_line_items_are_accepted` | Covered; DEF-06 open (quantity 50 is rejected) |
| R2 | GUEST 0%, STUDENT 10%, STAFF 15% | `tests/blackbox/test_decision_table_r2r3r4.py` cases DT-R1-R12; `tests/unit/test_loyalty_r7.py` student cases | Covered; DEF-01 open (STAFF discount is 5% instead of 15%) |
| R3 | WELCOME5 5.00 once per customer; BULK20 20% at >=200; coupon after customer discount; one coupon | `test_decision_table_r2r3r4.py`; `test_bva_bulk20_threshold_*`; `test_r3_welcome5_only_once_per_customer`; `test_valid_coupon_is_applied_and_marked_used` | Covered; DEF-02, DEF-03, DEF-05 open |
| R4 | Free shipping at discounted total >=100 or STAFF; otherwise 7.50 | `test_decision_table_r2r3r4.py`; `test_bva_shipping_threshold_*`; branch tests in `tests/whitebox/test_pricing_branch_coverage.py` | Covered; DEF-04 open (exactly 100.00 is charged) |
| R5 | CREATED-PAID-SHIPPED-DELIVERED/CANCELLED; cancel only CREATED/PAID; refund on paid cancel | `tests/blackbox/test_state_transition_r5.py` (12 transitions); `tests/integration/test_api_integration.py` life cycle; `tests/e2e/test_ui_journeys.py` | Covered; DEF-07, DEF-08 and DEF-11 open |
| R6 | No payment when any item is out of stock | `tests/unit/test_order_service_doubles.py` stock tests; `tests/unit/test_adequacy_mutants.py`; `exploratory/session_probe.py` | Partly covered; DEF-09 and DEF-10 open |
| R7 | Extra 2% for eligible STUDENT orders with 5+ items, after student discount and before coupons | `tests/unit/test_loyalty_r7.py` (13 tests); create-order integration path | Implemented test-first; passing |

## 2. Results summary

| Metric | Result |
|--------|--------|
| Tests collected/run | **104** |
| Passed | **90** |
| Failed (unexpected) | **0** |
| Expected failures (`xfail(strict=True)`) | **14** |
| Coverage, branch-enabled | **93.82%** (302 statements, 14 missed; 70 branches, 5 partial) |
| Mutation score | **78.79%** (156/198 killed; 42 survived) |
| Static analysis | Ruff configured profile: **clean**; Bandit: **1 Medium** SQL-injection finding (B608); extended Ruff audit: 11 findings ([details](static-analysis.md)) |
| CI quality gate | `pytest` plus `--cov-fail-under=80`; Task 10 run [48631892162](https://github.com/Marcelofury/campus-shop/actions/runs/48631892162) and Task 11 run [48858868846](https://github.com/Marcelofury/campus-shop/actions/runs/48858868846): **success** |

The 14 expected failures are deliberate strict-xfail markers for known seeded defects, not passes ([automation](automation.md), [adequacy](adequacy.md)). The mutation score improved from 67.17% to 78.79%; the remaining survivors are mostly equivalent mutants or boundaries blocked by open defects. [Performance evidence](performance.md) shows the 50-user load target met (24.75 req/s, 0 failures, p95 27 ms); stress testing exposed coupon-concurrency errors and unbounded in-memory growth.

## 3. Defects by severity

**High (6):** DEF-01 STAFF discount is 5% instead of 15% (High/High); DEF-05 WELCOME5 can be reused (High/Medium); DEF-07 paid order cancelled without refund (High/High); DEF-08 SHIPPED order can be cancelled (High/Medium); DEF-09 single-unit out-of-stock payment not blocked (High/Low); DEF-10 duplicate line items bypass the aggregate stock check (High/High, exploratory).

**Medium (2):** DEF-02 coupon applied before customer discount (Medium/Medium); DEF-06 quantity 50 wrongly rejected (Medium/Low).

**Low (3):** DEF-03 BULK20 rejects exactly 200.00 (Low/Medium); DEF-04 free shipping missing at exactly 100.00 (Low/High); DEF-11 terminal orders keep Pay and Cancel enabled in the UI (Low/Medium, exploratory).

The full reports and reproducers are in [`defects/`](../defects/README.md). Task 10 also found security risks that are release blockers ([security](security.md)): cross-customer order access, anonymous shipping, coupon SQL injection, weak self-asserted identity, and missing security headers. The usability audit ([usability](usability.md)) found three axe violations, including a 3.54:1 contrast failure.

## 4. Release recommendation

**Do not ship.** The automated suite is green, but 6 high-severity defects remain, including incorrect staff pricing, reusable WELCOME5, a missing refund on paid cancellation, cancellation of shipped orders, and two ways to oversell stock (DEF-09 and the new DEF-10). These affect revenue, inventory integrity and customer money. The SQL injection and broken access-control findings are additional blockers. A green CI result only proves that known failures are marked as expected and coverage is above 80%; it does not prove the business rules are correct.

**Conditions for release:** fix all high-severity defects and the security blockers; convert the strict xfails to passing tests or remove stale markers; parameterise the coupon query and enforce ownership/authentication; re-run the full suite, DAST and accessibility checks; update the traceability matrix and defect status. Medium and low defects should then be scheduled, with the boundary corrections and terminal-state UI fix included in the next increment.

## 5. Repository organisation and process

`src/` is unchanged except the additive R7 implementation. Tests are organised by layer (`tests/unit`, `blackbox`, `whitebox`, `integration`, `e2e`); deliverables are in `docs/`; defect reports are in `defects/`; evidence is in `reports/`, `perf/` and `exploratory/`; CI is in `.github/workflows/ci.yml`. Commits are task-scoped and ordered from Task 1 (`47ea7e5`) to Task 11 (`1c79315`), with separate `RED`, `GREEN` and `REFACTOR` commits for R7. Task 12 adds this report and the final repository notes in its own commit.

## 6. Integrity Statement

This is my individual submission. I used the opencode AI assistant (model `big-pickle`) throughout: it helped plan and draft tests, documentation, defect reports and this summary; it ran commands for pytest, coverage, mutation, load, security, usability and exploratory probes and summarised their output. I reviewed every AI-generated change, checked it against the repository and tool output, and I can explain and defend all submitted work in the viva. I did not share or copy test cases, code, reports or results with classmates; I remain responsible for all committed work and evidence.
