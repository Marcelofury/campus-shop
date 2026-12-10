# Security Testing (Task 10)

## 1. Scope and environment

The target is the local CampusShop service and its single-page UI. Application
code is the Task 9 build (`ef75bc1`); no production code was changed for this
task. Every test below was run against a fresh in-process instance with the
default in-memory inventory and coupon database.

| Item | Value |
|------|-------|
| Application | CampusShop, `src/campusshop/` unchanged since Task 9 |
| Host | Windows, 8 logical processors, 15.7 GB RAM |
| Server | Flask 3 development server on `127.0.0.1`, ephemeral port |
| Checklist client | Python 3.14.3, `requests` |
| DAST tool | OWASP ZAP 2.17.1 (Crossplatform zip), Java 27.0.1.1 |
| Scan mode | Spider + passive baseline; requests seeded through the ZAP proxy |
| Docker | Not available; ZAP was run directly from the extracted zip |

The repository did not include a pre-configured DAST job. ZAP was therefore
downloaded from the official GitHub release and driven through its local API.
The in-process test server means the scan is reproducible without starting
`python -m campusshop` in another terminal.

## 2. Method

**OWASP checklist.** Five OWASP Top 10 (2021) categories were selected because
they map to the service's attack surface: access control, injection, insecure
design, security misconfiguration, and authentication. `security/owasp_checks.py`
starts the app, runs nine requests/probes, and records the expected result, the
observed result, a verdict, severity and remediation. The script writes
`reports/security/owasp-results.json` and `owasp-results.txt`.

**DAST.** `security/dast_zap.py` starts the app and a headless ZAP daemon, sends
ten authenticated/anonymous requests through the ZAP proxy, spiders `/ui`, waits
for the passive scan to drain, and writes the official ZAP HTML/JSON reports plus
the raw and grouped alerts. There is no authentication context to configure:
the API uses a plain `X-Customer-Id` request header.

**Severity.** Qualitative severity (High/Medium/Low) reflects impact and
likelihood on the actual service, not a CVSS vector. ZAP's own risk/confidence
values are shown separately in the triage table so the two scales are not
confused.

## 3. OWASP Top 10 checklist

Nine checks were run. **Eight were vulnerable and one was a positive control
that passed.** Every finding is reproducible with the script.

| ID | Category | Test | Expected | Observed | Result | Severity |
|----|----------|------|----------|----------|--------|----------|
| A01-IDOR | A01 Broken Access Control | `GET /orders/ORD-1001` as `mallory` for an order owned by `alice` | 404 | 200, body contains `customer_id: alice` | Vulnerable | High |
| A01-SHIP | A01 Broken Access Control | Pay an order, then `POST /orders/{id}/ship` with no `X-Customer-Id` | 401/403 | 200, status `SHIPPED` | Vulnerable | High |
| A03-SQLI | A03 Injection | Create an order with coupon `x' OR '1'='1` | 400 unknown coupon | 201, order created with the payload as `coupon` | Vulnerable | High |
| A04-COUPON-REUSE | A04 Insecure Design | Use `WELCOME5` twice for the same customer | Second order 400 | 201 and 201 | Vulnerable | Medium |
| A04-RATE | A04 Insecure Design | 30 rapid `POST /orders` for one customer | 429 + `Retry-After` after a threshold | 30 x 201, 0 x 429 | Vulnerable | Medium |
| A05-HEADERS | A05 Security Misconfiguration | Inspect `/ui` response headers | Security headers, no version disclosure | Missing `X-Content-Type-Options`, `X-Frame-Options`, CSP, `Referrer-Policy`, `Permissions-Policy`; `Server: Werkzeug/3.1.9 Python/3.14.3` | Vulnerable | Low |
| A05-PRODUCTS | A05 Security Misconfiguration | `GET /products` without the customer header | 401 per README | 200 | Vulnerable | Low |
| A05-ERRORS | A05 Security Misconfiguration | `GET /missing-endpoint` | 404 JSON without a traceback | 404 `{"error": ...}`, no traceback | Pass | Low |
| A07-AUTH | A07 Identification and Authentication Failures | New session with only `X-Customer-Id: alice` pays alice's order; unregistered ID creates an order | 401/403 without a valid credential | Pay 200; unregistered create 201; missing header 401 | Vulnerable | High |

### 3.1 A01: broken access control

`OrderService.get_order` returns `_find(order_id)` and ignores its
`customer_id` argument (`src/campusshop/service.py:75`). The route therefore
returns any order to any caller that supplies a header. `mallory` received
alice's order `ORD-1001`, including pricing and customer id, with HTTP 200
instead of the documented 404.

`ship` and `deliver` do not call `customer_id()` at all
(`src/campusshop/app.py:69-75`). A paid order was shipped by an anonymous
session that sent no identity header. The README describes these as back-office
endpoints with no ownership check; in this build they also have no
authentication, so exposing them on the same origin as the storefront is a high
risk. The pay/cancel paths do enforce ownership (`_owned`), which is why the
IDOR is specific to `GET /orders/{id}`, `ship` and `deliver`.

### 3.2 A03: injection

`CouponRepository.exists` interpolates the coupon into SQL
(`src/campusshop/coupons.py:14`). The tautology payload closes the literal and
adds an always-true condition, so an unknown coupon is accepted and the order is
created. This is the same defect reported as DEF-01 and flagged by Bandit
B608/Ruff S608 in Task 8. Because the result is reduced to a boolean, this is a
boolean-based injection rather than a reflected data leak; it still bypasses
coupon validation and leaves the SQL construction pattern exploitable.

### 3.3 A04: insecure design

`WELCOME5` is described as once per customer, and `mark_used` writes to
`coupon_usage`, but `create_order` never calls `has_used` before accepting the
coupon. The second order was accepted with the same coupon and customer
(DEF-05), which is a business-logic abuse: the discount can be repeated without
limit.

The service also has no rate limiting or anti-automation control. Thirty
sequential order creations for one customer all returned 201 and none returned
429. This is compounded by the unbounded `_orders` dictionary identified in the
Task 9 soak analysis, so a client can grow process memory with orders that are
never pruned.

### 3.4 A05: security misconfiguration

The UI response lacks the common browser-hardening headers and discloses the
exact Werkzeug and Python versions. There are no cookies in this build, so
cookie flags (`HttpOnly`, `Secure`, `SameSite`) are not applicable; identity is
carried in a request header instead. The 404 handler is a positive control: it
returns a generic JSON error and does not expose a debug traceback.

`GET /products` returns 200 without the header even though the README says every
request needs `X-Customer-Id`. This may be an intentional public-catalogue
decision, but the API contract and the implementation disagree; it is recorded
as low severity and should be clarified rather than silently left inconsistent.

### 3.5 A07: authentication failures

There is no authentication or session token. The only identity is the
client-controlled `X-Customer-Id` header, and any value is accepted. A brand-new
session that set only `X-Customer-Id: alice` was able to pay alice's order, and
an unregistered id (`unregistered-user`) was able to create an order. The 401
when the header is absent is not authentication; it only checks that some value
is present. This finding makes the A01 IDOR and the back-office endpoints
reachable by anyone who can guess or observe a customer id.

## 4. DAST results and alert triage

The ZAP scan produced **20 alert instances from 5 unique alerts**. Four unique
alerts are real configuration weaknesses and one is an informational fingerprint.
This satisfies the requirement to triage at least five alerts; the low number of
unique alerts is expected for a passive baseline on a small API with no forms.

| # | ZAP alert (risk / confidence) | TP/FP | Severity | Evidence | Triage decision |
|---|-------------------------------|-------|----------|----------|-----------------|
| 1 | Content Security Policy (CSP) Header Not Set (Medium / High) | True positive | Medium | `/ui` response has no CSP | Add a restrictive CSP as defence in depth; the page loads no third-party scripts |
| 2 | Missing Anti-clickjacking Header (Medium / Medium) | True positive | Medium | No `X-Frame-Options` or CSP `frame-ancestors`; UI exposes order/pay/cancel actions | Send `X-Frame-Options: DENY` or `frame-ancestors 'none'` |
| 3 | Modern Web Application (Informational / Medium) | False positive | Informational | ZAP fingerprinting of `/ui`; no exploitable behaviour | No action; this is an informational detection, not a vulnerability |
| 4 | Server Leaks Version Information via "Server" HTTP Response Header Field (Low / High) | True positive | Low | `Server: Werkzeug/3.1.9 Python/3.14.3` on 10 URLs | Suppress/replace the `Server` header at the reverse proxy |
| 5 | X-Content-Type-Options Header Missing (Low / Medium) | True positive | Low | Missing on 7 responses, including `/ui`, `/products` and order endpoints | Add `X-Content-Type-Options: nosniff` |

The ZAP scan is a **passive baseline**. It does not attempt SQL injection or
access-control bypasses, so it did not rediscover the A03/A01/A07 issues; those
were verified by the checklist probes. Conversely, the checklist does not
exercise every header on every route, which is why the two methods complement
each other. The "Modern Web Application" alert is a classic example of a
tool-reported informational hit that should not be counted as a defect.

Raw evidence in `reports/security/`:

| File | Content |
|------|---------|
| `zap-report.html`, `zap-report.json` | Official ZAP reports |
| `zap-alerts.json` | Raw alert instances with evidence fields |
| `zap-alerts-summary.json` | Grouped alerts (name, risk, confidence, URLs) |
| `zap-summary.md` | Human-readable alert and seeded-request summary |
| `zap-console.txt` | Scan timeline (target, seeded requests, spider, passive scan) |
| `zap-daemon.log` | ZAP daemon output |
| `owasp-results.json`, `owasp-results.txt` | Checklist results and evidence |

## 5. Findings summary and priority

| Priority | Finding | Source | Linked defect |
|----------|---------|--------|---------------|
| High | Self-asserted identity; anyone can act as any customer | A07 | No authentication model |
| High | Cross-customer order read (IDOR) | A01 | `get_order` ignores owner |
| High | Anonymous shipment of a paid order | A01 | No auth on `ship`/`deliver` |
| High | Coupon SQL injection | A03 | DEF-01 (Bandit B608 / Ruff S608) |
| Medium | Single-use coupon can be reused | A04 | DEF-05 |
| Medium | No rate limiting; unbounded order growth | A04 | Task 9 memory finding |
| Medium | Missing CSP | ZAP | -- |
| Medium | Missing anti-clickjacking header | ZAP | -- |
| Low | Missing `X-Content-Type-Options`, `Referrer-Policy`, `Permissions-Policy` | A05/ZAP | -- |
| Low | Werkzeug/Python version disclosure | A05/ZAP | -- |
| Low | `/products` header inconsistency | A05 | -- |
| Positive | 404 handler returns generic JSON without a traceback | A05 | -- |

Recommended order of work:

1. Replace the identity header with an authenticated session/token, derive the
   customer from the credential, and require a separate back-office role for
   `ship` and `deliver`.
2. Add the ownership check to `get_order` and return 404 for non-owners.
3. Parameterize the coupon query and validate the coupon against an allow-list;
   enforce `has_used` before accepting `WELCOME5` (DEF-01, DEF-05).
4. Add per-customer rate limiting and bound the lifetime/retention of
   `_orders`; return 429 with `Retry-After`.
5. Add the security headers, suppress the version header, and clarify whether
   `/products` is public. Add `Cache-Control: no-store` to order responses as a
   related hardening step.

## 6. Limitations

- The DAST run is a passive baseline, not an active attack. It finds
  configuration and header issues, not logic or authorization flaws.
- The ZAP proxy was seeded with ten requests; it did not crawl the whole API
  because the UI makes only a catalogue fetch and the API has no hypermedia
  links.
- No authentication context exists to configure, so ZAP could not test
  role-based access control.
- The service is in-memory and local; production headers, TLS/HSTS, cookies,
  reverse proxies and persistent storage were not present to test.
- Severity is qualitative and based on this build; it is not a CVSS score.
- Automated scanners have false negatives. The checklist probes are targeted
  and do not prove the absence of other injection or access-control flaws.

## 7. Reproduction

```powershell
# OWASP checklist (starts and stops its own server)
.venv\Scripts\python.exe security\owasp_checks.py

# DAST: download and extract the ZAP 2.17.1 Crossplatform zip first
$env:ZAP_HOME = "C:\tools\ZAP_2.17.1"
.venv\Scripts\python.exe security\dast_zap.py --zap-home $env:ZAP_HOME
```

ZAP 2.17.1 needs Java 17 or newer; it was verified on Java 27.0.1.1. The daemon
listens on `127.0.0.1:8090` by default; use `--zap-port` if that port is busy.
The first ZAP start may download add-ons. All reports are overwritten in
`reports/security/`.
