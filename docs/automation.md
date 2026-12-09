# Test Automation and CI/CD

The pipeline is defined in [`.github/workflows/ci.yml`](../.github/workflows/ci.yml).
It runs on every `push` and `pull_request` in a single `quality-gate` job on
`ubuntu-latest` with Python 3.12, and it exercises every layer of the test
pyramid before enforcing the quality gate.

## Pipeline stages

| # | Stage | Command | Purpose |
|---|-------|---------|---------|
| 1 | Build | `pip install -r requirements-dev.txt` | Install application and test dependencies |
| 2 | Lint | `ruff check src tests` | Static analysis with the rule set in [`ruff.toml`](../ruff.toml) |
| 3 | Unit and white-box | `pytest tests/unit tests/whitebox` | Fast isolated logic, branch and loop coverage |
| 4 | Black-box | `pytest tests/blackbox` | EP, BVA, decision-table and state-transition specification tests |
| 5 | Integration | `pytest tests/integration` | Flask API wiring, contracts and in-memory gateways |
| 6 | End-to-end | `python -m playwright install --with-deps chromium` then `pytest tests/e2e` | Browser journeys through the real UI |
| 7 | Coverage and gate | `pytest tests --cov=campusshop --cov-branch --cov-fail-under=80` | Combined coverage plus the gate |
| 8 | Publish | `actions/upload-artifact@v4` (`reports/ci/`) | JUnit XML and coverage XML/HTML reports |

Each test stage writes a JUnit XML report, and the final stage writes coverage
XML and HTML. The publish step runs with `if: always()` so the reports are
available even when the gate fails.

## Quality gate

The job fails when either condition is true:

- any test fails (every `pytest` step returns a non-zero exit code), or
- line coverage of the `campusshop` package is below **80%**
  (`--cov-fail-under=80`).

Current status on the default branch: **93.82% line coverage**, 90 passed,
14 expected failures, 0 unexpected failures. The 14 expected failures are
`xfail(strict=True)` markers that document known seeded defects; a strict
`xfail` also fails the suite if the behaviour is ever fixed without removing
the marker, so the defect record cannot go stale silently.

## End-to-end tests and the Page Object Model

The browser tests live in `tests/e2e/`:

- `pages/campus_shop_page.py` - the `CampusShopPage` Page Object wrapping the
  `/ui` controls (`customer-id`, `customer-type`, `sku`, `quantity`, `coupon`,
  the Order/Pay/Cancel buttons and the result panel).
- `conftest.py` - starts the Flask application on an ephemeral port through
  `werkzeug.serving.make_server` in a background thread, waits for `/health`,
  and provides a headless Chromium page fixture.
- `test_ui_journeys.py` - three journeys: create an order and check the
  `CREATED` status and total, pay an order and check `PAID`, and submit an
  invalid quantity to check the `Error 400` message.

No selectors are duplicated in the tests; all interaction goes through the
Page Object.

## Test pyramid report

| Layer | Location | Tests | Notes |
|-------|----------|-------|-------|
| Unit and white-box (incl. smoke) | `tests/unit`, `tests/whitebox`, `tests/test_smoke.py` | 42 | Isolated, sub-second; test doubles for gateways |
| Black-box specification (API, in-process) | `tests/blackbox` | 43 | EP/BVA, decision table, state transitions; 12 strict `xfail` for seeded defects |
| Integration | `tests/integration` | 16 | Flask client, wiring and `GET /orders/{id}` contract |
| End-to-end (UI) | `tests/e2e` | 3 | Playwright + Page Object Model against a live server |
| **Total** | | **104** | 90 passing, 14 expected failures |

The suite is bottom-heavy: unit, white-box and in-process black-box tests make
up the fast base (85 of 104), integration adds realistic wiring, and only three
slow browser journeys sit at the top. The black-box tests use the Flask test
client rather than a browser, so they stay in the fast lower-middle of the
pyramid instead of duplicating E2E cost.

## Gate demonstration

The gate was proven on the temporary `ci-gate-demo` branch by committing a
deliberately failing test and then reverting it:

1. **Failing run** - commit `1148ea6` adds `tests/unit/test_ci_gate_probe.py`
   with an intentional `assert False`. The unit stage fails and the job is red.
   https://github.com/Marcelofury/campus-shop/actions/runs/48100383973
2. **Passing run** - the following commit `a04e8e4` removes the probe. All
   stages, including the 80% coverage gate, pass and the job is green.
   https://github.com/Marcelofury/campus-shop/actions/runs/48100633674

The Task 6 implementation commit on `main` (`4ebeebd`) also passes the full
pipeline:

https://github.com/Marcelofury/campus-shop/actions/runs/48099960323

## Running locally

```bash
pip install -r requirements-dev.txt
python -m playwright install chromium
ruff check src tests
pytest tests --cov=campusshop --cov-branch --cov-fail-under=80
```
