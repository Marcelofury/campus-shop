# Performance and Load Testing (Task 9)

## 1. Scope and environment

The target is the local CampusShop REST service only. The two endpoints required
by the task were exercised:

- `POST /orders` (write),
- `GET /orders/{id}` (read).

| Item | Value |
|------|-------|
| Application | CampusShop, application code at commit `bd8bf3c` |
| Host | Intel Core i3-1315U, 8 logical processors, 15.7 GB RAM, Windows |
| Server | `python -m campusshop` (Flask 3.0 development server, threaded), `127.0.0.1:5000` |
| Load generator | Locust 2.48.0 on Python 3.14.3 (same host as the server) |
| Workload script | `perf/locustfile.py` |
| Runner | `perf/run_perf.ps1` (starts/stops the server, captures all results) |

The client and the server share the same machine, so the numbers describe this
laptop and the Flask development server, not production capacity.

## 2. Workload model

**Users.** The assumed expected peak is **50 concurrent shoppers**, roughly a
class change in a university store. Each virtual user has a unique
`X-Customer-Id`; one in three is a `STUDENT` whose ID ends in
`@stud.campus.edu`, so the R7 loyalty path is also exercised. Every user creates
one order on arrival (`on_start`) and then reads that order, replacing the
reference whenever a new order is written.

**Request mix.** 80% reads and 20% writes, implemented with Locust task weights
`@task(4)` for `GET /orders/{id}` and `@task(1)` for `POST /orders`. This models
a storefront where most traffic views an existing order while a minority places
new ones.

**Think time and rate.** Uniform 1-3 s between requests (mean 2 s), i.e. about
0.5 requests per user per second, so 50 users produce roughly 25 req/s.

**Data.** Carts contain 1-3 line items from `NOTEBOOK`/`MUG`/`TSHIRT` with
quantities 1-4 (2-4 for STUDENT carts, to reach the 5-unit loyalty threshold).
Of the writes, 70% have no coupon, 15% use `WELCOME5`, and 15% use `BULK20` with
`TSHIRT x 15` (subtotal 225.00, above the 200.00 threshold). This exercises both
pricing paths and the coupon SQLite path.

**Ramp-up.** The expected-load run ramps 0 -> 50 users at 5 users/s (~10 s) and
holds 50 users for 150 s. The stress run increases in 20 s stages:
20 -> 50 -> 100 -> 200 -> 300 -> 400 users with spawn rates
5/10/20/40/60/80 users/s (120 s total).

## 3. Execution

```
# terminal 1
$env:PYTHONPATH = "src"; .venv\Scripts\python.exe -m campusshop

# terminal 2, from the repository root
powershell -ExecutionPolicy Bypass -File perf\run_perf.ps1
```

The runner waits for `/health`, runs a 10 s smoke profile (5 users) as a sanity
check, then the expected-load and stress profiles, records the server RSS after
each phase, and always stops the server. Locust was run headless with
`--csv --csv-full-history --html --only-summary`.

Artifacts in `reports/perf/`:

| File | Content |
|------|---------|
| `load_stats.csv`, `stress_stats.csv` | counts, failures, min/median/max/average, throughput |
| `load_stats_history.csv`, `stress_stats_history.csv` | per-interval percentiles, RPS, user count, failures |
| `load.html`, `stress.html` | self-contained charts (response time, RPS, users over time) |
| `load_failures.csv`, `stress_failures.csv` | failure messages and occurrences |
| `rss.log` | server RSS after each phase |
| `server_errors.txt` | non-2xx server access-log lines |
| `coupon_contention.txt`, `perf/coupon_contention.py` | concurrency diagnostic (Section 5.3) |
| `run.log` | full Locust console output |

## 4. Results

### 4.1 Expected load (50 users, 150 s)

| Endpoint | Requests | Failures | Throughput | p50 | p95 | p99 | Max |
|----------|----------|----------|------------|-----|-----|-----|-----|
| `GET /orders/{id}` | 2,969 | 0 (0.00%) | 19.71 req/s | 6 ms | 19 ms | 54 ms | 145 ms |
| `POST /orders` | 759 | 0 (0.00%) | 5.04 req/s | 16 ms | 38 ms | 64 ms | 188 ms |
| **Aggregate** | **3,728** | **0 (0.00%)** | **24.75 req/s** | **7 ms** | **27 ms** | **56 ms** | **188 ms** |

The expected load is comfortably met: no failures, p95 27 ms and p99 56 ms at
about 25 req/s. Throughput is stable at 24-26 req/s after the ramp. Short p99
bumps to ~130 ms (max 188 ms) occur periodically, consistent with garbage
collection and coupon SQLite commits.

### 4.2 Stress test (20 -> 400 users, 120 s)

| Endpoint | Requests | Failures | Throughput | p50 | p95 | p99 | Max |
|----------|----------|----------|------------|-----|-----|-----|-----|
| `GET /orders/{id}` | 8,147 | 0 (0.00%) | 67.59 req/s | 20 ms | 170 ms | 420 ms | 1,555 ms |
| `POST /orders` | 2,490 | 15 (0.60%) | 20.66 req/s | 36 ms | 720 ms | 1,300 ms | 1,562 ms |
| **Aggregate** | **10,637** | **15 (0.14%)** | **88.25 req/s** | **23 ms** | **220 ms** | **1,000 ms** | **1,562 ms** |

Peak observed throughput was **202 req/s at 400 users** (interval p95 130 ms,
p99 330 ms). The per-user request rate stays near 0.48 req/s at every stage, so
throughput scales with users until queuing starts to dominate latency.

**Degradation by stage (steady-state intervals, aggregated):**

| Users | Throughput | p95 | p99 | Failures (cumulative) |
|-------|------------|-----|-----|-----------------------|
| 20 | ~10 req/s | 22-55 ms | 36-215 ms | 1 |
| 50 | ~25 req/s | 70-110 ms | 120-170 ms | 1-3 |
| 100 | ~50 req/s | 37-100 ms | 86-150 ms | 3 |
| 200 | ~100 req/s | 39-250 ms | 100-420 ms | 5 |
| 300 | ~150 req/s | 61-110 ms | 82-300 ms | 10 |
| 400 | ~190-202 req/s | 130-230 ms | 330-550 ms | 15 |

Stage transitions (for example 200 -> 300 and 300 -> 400) produce short spikes:
p99 reaches ~1.5 s and the maximum response time 1,562 ms, because up to 100 new
users spawn within seconds and each performs an `on_start` POST. Once the spawn
burst drains, latency settles at the values above.

**Saturation point.** The knee is at **~300-400 users (≈150-200 req/s)**. From
300 to 400 users, steady p95 roughly doubles (≈80-110 ms -> ≈130-230 ms) and p99
roughly doubles (≈150-250 ms -> ≈330-550 ms) while throughput per user stays
constant. Throughput is still rising at 400 users, so this is the onset of
queuing degradation rather than a hard ceiling; a larger run or a production
WSGI server would be needed to confirm where throughput plateaus.

### 4.3 Errors

All 15 failures were writes: 9 x `400 {"error":"unknown coupon"}` and 6 x
`500 {"error":"internal error"}`. They are not a simple function of load (the
first 500 appeared at 20 users), which points to a concurrency defect rather
than exhausted capacity. Section 5.3 reproduces the cause.

## 5. Analysis

### 5.1 Expected load verdict

The service meets the assumed 50-user peak with large headroom: 0 failures,
p95 27 ms, p99 56 ms. Reads are about twice as fast as writes (p95 19 ms vs
38 ms) because order creation performs pricing, coupon checks and (for coupon
orders) SQLite writes.

### 5.2 Most likely bottlenecks

1. **Coupon persistence on one shared SQLite connection.** `CouponRepository`
   opens a single `sqlite3.Connection` with `check_same_thread=False` and no
   lock. Concurrent `exists()` (a string-built `SELECT`) and `mark_used()`
   (`INSERT` + `commit`) from Flask worker threads corrupt statement state.
   This is the direct cause of the 400/500 errors and it serialises coupon
   writes, making it the primary write-side bottleneck.
2. **Single-process Flask development server and the GIL.** All application
   code runs in one Python interpreter; the threaded dev server is not a
   production WSGI server. CPU-bound pricing and SQLite work serialise, which
   is why latency grows and p99 widens as users increase even though the host
   has 8 logical processors.
3. **Quadratic price resolution with simulated latency.** `_resolve_lines`
   recomputes `get_price` for every item once per item:
   `[self.inventory.get_price(i["sku"]) for i in items]` inside the loop over
   `items`. For k lines it makes k^2 calls, and `get_price` sleeps 1 ms to
   simulate a remote inventory call. A 3-line cart therefore spends 9 ms in
   simulated I/O; writes are affected more than reads (stress: POST p95 720 ms
   vs GET 170 ms; POST average 125 ms vs GET 50 ms).
4. **Unbounded in-memory growth.** `OrderService._orders` is never evicted and
   the `coupon_usage` table grows with every coupon write. Server RSS rose from
   **42.0 MB** at start to **45.1 MB** after the load run and **49.2 MB** after
   the stress run (`reports/perf/rss.log`), i.e. roughly 2 KB per order, with no
   sign of a plateau.

### 5.3 Root cause of the coupon errors (concurrency diagnostic)

`perf/coupon_contention.py` runs 8 threads x 400 iterations of
`exists("WELCOME5") + mark_used(...)` against one repository, exactly what the
threaded server does under concurrent coupon orders:

```
threads=8 iterations=400 expected_rows=3200
errors=674 missing_exists=794 usage_rows=2549 success_rate=79.7%
InterfaceError: bad parameter or other API misuse
```

So under contention the shared connection raises `sqlite3.InterfaceError`
(surfacing as HTTP 500), makes `exists()` return false negatives (HTTP 400
"unknown coupon"), and loses about one in five usage rows. This is a
correctness defect as well as the write bottleneck; the fix is a per-thread
connection or a lock around the repository, plus a parameterized query.

### 5.4 Soak test to detect memory leaks

The test type to add is a **soak (endurance) test**: hold the expected load
(50 users, 80/20 mix, 1-3 s think time) for 2-4 hours, ideally overnight. The
run above lasted only 150 s per profile, which cannot expose a slow leak.

During the soak I would watch:

- server RSS over time (slope per hour) and Python `tracemalloc` top allocations;
- `len(OrderService._orders)` and the `coupon_usage` row count, which should be
  bounded if eviction/retention is added;
- p50/p95/p99 drift and error rate over time (a leak usually shows as slowly
  rising latency before OOM);
- GC counts/collections, thread count and open file descriptors;
- for a persistent store, database file size and disk I/O.

Alert if RSS keeps growing monotonically after warm-up (for example more than
~5 MB/hour) or if p99 drifts beyond twice the baseline. Given the code, the
most likely leak is the unbounded `_orders` dictionary (and the in-memory
`coupon_usage` table), so those are the primary signals.

## 6. Limitations

- Client and server share one laptop and 8 logical cores; Locust competes with
  the app for CPU, so absolute throughput is a lower bound for this host.
- The Flask development server is not representative of a production WSGI
  deployment; a multi-worker server would change the saturation point.
- Loopback latency is negligible and there is no real network or database.
- The workload exercises only `POST /orders` and `GET /orders/{id}` as required;
  payment, shipping and cancellation are out of scope for this task.
- Stage-transition spikes include synchronised `on_start` writes, so they are
  partly an artefact of the ramp, not only steady-state behaviour.
- 400 users is the onset of degradation, not a measured hard ceiling.

## 7. Reproduction

```
$env:PYTHONPATH = "src"

# Bottleneck diagnostic (expect errors on the current code):
.venv\Scripts\python.exe perf\coupon_contention.py

# Full load + stress run (server started/stopped by the script):
powershell -ExecutionPolicy Bypass -File perf\run_perf.ps1
```
