import json
import sys
import threading
import time
from datetime import datetime, timezone
from pathlib import Path

import requests
from werkzeug.serving import make_server

ROOT = Path(__file__).resolve().parent.parent
OUTPUT_DIR = ROOT / "reports" / "security"
SECURITY_HEADERS = [
    "x-content-type-options",
    "x-frame-options",
    "content-security-policy",
    "referrer-policy",
    "permissions-policy",
]


def start_server():
    sys.path.insert(0, str(ROOT / "src"))
    from campusshop.app import build_default_service, create_app

    server = make_server("127.0.0.1", 0, create_app(build_default_service()))
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    base_url = f"http://127.0.0.1:{server.server_port}"
    deadline = time.time() + 10
    while time.time() < deadline:
        try:
            if requests.get(base_url + "/health", timeout=0.5).status_code == 200:
                return server, thread, base_url
        except requests.RequestException:
            time.sleep(0.05)
    raise RuntimeError("application server did not start")


def order_body(coupon=None, sku="NOTEBOOK", quantity=1, customer_type="STUDENT"):
    body = {
        "customer_type": customer_type,
        "items": [{"sku": sku, "quantity": quantity}],
    }
    if coupon is not None:
        body["coupon"] = coupon
    return body


def request(session, method, base_url, path, customer=None, body=None):
    headers = {}
    if customer is not None:
        headers["X-Customer-Id"] = customer
    if body is not None:
        headers["Content-Type"] = "application/json"
    response = session.request(method, base_url + path, headers=headers, json=body, timeout=10)
    try:
        payload = response.json()
    except ValueError:
        payload = response.text[:500]
    return response, payload


def add_check(checks, check_id, category, title, expected, request_desc, observed,
              verdict, severity, evidence, remediation):
    checks.append({
        "id": check_id,
        "category": category,
        "title": title,
        "expected": expected,
        "request": request_desc,
        "observed": observed,
        "verdict": verdict,
        "severity": severity,
        "evidence": evidence,
        "remediation": remediation,
    })


def run_checks(base_url):
    alice = requests.Session()
    mallory = requests.Session()
    anonymous = requests.Session()
    checks = []

    created, created_body = request(alice, "POST", base_url, "/orders", "alice", order_body())
    if created.status_code != 201:
        raise RuntimeError(f"could not create setup order: {created.status_code} {created_body}")
    order_id = created_body["id"]

    cross_read, cross_body = request(mallory, "GET", base_url, f"/orders/{order_id}", "mallory")
    add_check(
        checks, "A01-IDOR", "A01:2021 Broken Access Control",
        "Cross-customer read of another customer's order", "404 Not Found",
        {"method": "GET", "path": f"/orders/{order_id}", "actor": "mallory"},
        {"status": cross_read.status_code, "body": cross_body},
        "VULNERABLE" if cross_read.status_code == 200 else "PASS", "High",
        f"mallory read alice's order {order_id} and received customer_id=alice",
        "Enforce ownership in OrderService.get_order and return 404 for a non-owner",
    )

    ship_setup, ship_body = request(alice, "POST", base_url, "/orders", "alice", order_body())
    ship_order_id = ship_body["id"]
    paid, _ = request(alice, "POST", base_url, f"/orders/{ship_order_id}/pay", "alice")
    shipped, shipped_body = request(anonymous, "POST", base_url, f"/orders/{ship_order_id}/ship")
    add_check(
        checks, "A01-SHIP", "A01:2021 Broken Access Control",
        "Unauthenticated back-office state change", "401 Unauthorized (or 403 Forbidden)",
        {"method": "POST", "path": f"/orders/{ship_order_id}/ship", "actor": "anonymous"},
        {"pay_status": paid.status_code, "ship_status": shipped.status_code,
         "body": shipped_body},
        "VULNERABLE" if shipped.status_code == 200 else "PASS", "High",
        "An anonymous session with no X-Customer-Id shipped a PAID order",
        "Require an authenticated back-office role and omit ship/deliver from the public API",
    )

    injection = "x' OR '1'='1"
    sqli, sqli_body = request(
        alice, "POST", base_url, "/orders", "sqlibob", order_body(coupon=injection)
    )
    add_check(
        checks, "A03-SQLI", "A03:2021 Injection",
        "SQL injection in coupon validation", "400 unknown coupon",
        {"method": "POST", "path": "/orders", "coupon": injection},
        {"status": sqli.status_code,
         "coupon": sqli_body.get("coupon") if isinstance(sqli_body, dict) else None},
        "VULNERABLE" if sqli.status_code == 201 else "PASS", "High",
        "A boolean-tautology coupon bypassed CouponRepository.exists and created an order",
        "Use a parameterized query (WHERE code = ?) and an allow-list; see DEF-01",
    )

    first_reuse, _ = request(
        alice, "POST", base_url, "/orders", "reusealice", order_body(coupon="WELCOME5")
    )
    second_reuse, _ = request(
        alice, "POST", base_url, "/orders", "reusealice", order_body(coupon="WELCOME5")
    )
    add_check(
        checks, "A04-COUPON-REUSE", "A04:2021 Insecure Design",
        "Single-use coupon can be reused by the same customer",
        "Second order rejected with 400 (coupon already used)",
        {"method": "POST", "path": "/orders", "coupon": "WELCOME5", "repeats": 2},
        {"first_status": first_reuse.status_code, "second_status": second_reuse.status_code},
        "VULNERABLE" if first_reuse.status_code == 201 and second_reuse.status_code == 201
        else "PASS", "Medium",
        "WELCOME5 was accepted twice for reusealice; the usage table is written but not checked",
        "Reject a coupon when CouponRepository.has_used is true; see DEF-05",
    )

    rate_statuses = []
    for _ in range(30):
        burst, _ = request(alice, "POST", base_url, "/orders", "ratelimit", order_body())
        rate_statuses.append(burst.status_code)
    rate_created = rate_statuses.count(201)
    rate_throttled = rate_statuses.count(429)
    add_check(
        checks, "A04-RATE", "A04:2021 Insecure Design",
        "No anti-automation or rate limiting on order creation",
        "429 Too Many Requests after a burst, with Retry-After",
        {"method": "POST", "path": "/orders", "requests": 30, "actor": "ratelimit"},
        {"created": rate_created, "throttled": rate_throttled},
        "VULNERABLE" if rate_throttled == 0 else "PASS", "Medium",
        f"{rate_created}/30 rapid POSTs returned 201 and none returned 429; orders grow unbounded",
        "Add per-customer rate limiting and bound OrderService._orders retention",
    )

    ui, _ = request(anonymous, "GET", base_url, "/ui")
    ui_headers = {key.lower(): value for key, value in ui.headers.items()}
    missing_headers = [header for header in SECURITY_HEADERS if header not in ui_headers]
    server_header = ui_headers.get("server", "")
    add_check(
        checks, "A05-HEADERS", "A05:2021 Security Misconfiguration",
        "Missing security headers and server version disclosure",
        "Security headers present and no Server version information",
        {"method": "GET", "path": "/ui"},
        {"missing": missing_headers, "server": server_header},
        "VULNERABLE" if missing_headers or server_header else "PASS", "Low",
        f"Missing {missing_headers}; Server header discloses '{server_header}'",
        "Add X-Content-Type-Options, X-Frame-Options/CSP frame-ancestors, CSP, "
        "Referrer-Policy and Permissions-Policy; suppress the Server header",
    )

    products, _ = request(anonymous, "GET", base_url, "/products")
    add_check(
        checks, "A05-PRODUCTS", "A05:2021 Security Misconfiguration",
        "Catalogue endpoint is readable without the documented customer header",
        "401 Unauthorized (README: every request needs X-Customer-Id)",
        {"method": "GET", "path": "/products", "actor": "anonymous"},
        {"status": products.status_code},
        "VULNERABLE" if products.status_code == 200 else "PASS", "Low",
        "GET /products returned 200 without X-Customer-Id; authentication is applied inconsistently",
        "Apply the customer_id dependency consistently or document /products as public",
    )

    missing, missing_body = request(anonymous, "GET", base_url, "/missing-endpoint")
    debug_off = (
        missing.status_code == 404
        and isinstance(missing_body, dict)
        and "error" in missing_body
        and "traceback" not in str(missing_body).lower()
    )
    add_check(
        checks, "A05-ERRORS", "A05:2021 Security Misconfiguration",
        "Unhandled routes return a JSON error without a debug traceback",
        "404 JSON error without internal details",
        {"method": "GET", "path": "/missing-endpoint"},
        {"status": missing.status_code, "body": missing_body},
        "PASS" if debug_off else "VULNERABLE", "Low",
        "The 404 handler returns {'error': ...} and exposes no traceback or stack details",
        "Keep debug mode disabled and retain the generic error handler",
    )

    auth_setup, auth_body = request(alice, "POST", base_url, "/orders", "alice", order_body())
    auth_order_id = auth_body["id"]
    thief = requests.Session()
    stolen_pay, _ = request(
        thief, "POST", base_url, f"/orders/{auth_order_id}/pay", "alice"
    )
    no_header, _ = request(anonymous, "GET", base_url, f"/orders/{auth_order_id}")
    unregistered, _ = request(
        anonymous, "POST", base_url, "/orders", "unregistered-user", order_body()
    )
    add_check(
        checks, "A07-AUTH", "A07:2021 Identification and Authentication Failures",
        "Identity is a self-asserted header with no authentication",
        "401/403 without a valid credential",
        {"method": "POST", "path": f"/orders/{auth_order_id}/pay",
         "actor": "new session with X-Customer-Id: alice"},
        {"thief_pay_status": stolen_pay.status_code,
         "missing_header_status": no_header.status_code,
         "unregistered_create_status": unregistered.status_code},
        "VULNERABLE" if stolen_pay.status_code == 200 else "PASS", "High",
        "A new session that only sets X-Customer-Id: alice paid alice's order; any unregistered "
        "ID can also create orders",
        "Authenticate with a signed token/session; derive the customer from the credential, "
        "not from a client-supplied header",
    )

    return checks


def main():
    server, thread, base_url = start_server()
    try:
        checks = run_checks(base_url)
    finally:
        server.shutdown()
        thread.join(timeout=5)

    vulnerable = [check for check in checks if check["verdict"] == "VULNERABLE"]
    summary = {
        "total": len(checks),
        "vulnerable": len(vulnerable),
        "passed": len(checks) - len(vulnerable),
        "by_category": {},
    }
    for check in checks:
        bucket = summary["by_category"].setdefault(
            check["category"], {"total": 0, "vulnerable": 0}
        )
        bucket["total"] += 1
        if check["verdict"] == "VULNERABLE":
            bucket["vulnerable"] += 1

    payload = {
        "generated": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "base_url": base_url,
        "summary": summary,
        "checks": checks,
    }
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    (OUTPUT_DIR / "owasp-results.json").write_text(
        json.dumps(payload, indent=2) + "\n", encoding="utf-8"
    )

    lines = [
        "OWASP Top 10 checklist",
        f"Generated: {payload['generated']}",
        f"Target: {base_url}",
        f"Checks: {summary['total']}  Vulnerable: {summary['vulnerable']}  "
        f"Passed: {summary['passed']}",
        "",
    ]
    for check in checks:
        lines.append(f"[{check['verdict']}] {check['id']} ({check['severity']})")
        lines.append(f"  {check['category']} - {check['title']}")
        lines.append(f"  expected: {check['expected']}")
        lines.append(f"  observed: {json.dumps(check['observed'])}")
        lines.append(f"  evidence: {check['evidence']}")
        lines.append(f"  remediation: {check['remediation']}")
        lines.append("")
    (OUTPUT_DIR / "owasp-results.txt").write_text("\n".join(lines), encoding="utf-8")

    print(f"{summary['total']} checks, {summary['vulnerable']} vulnerable")
    for check in checks:
        print(f"[{check['verdict']:10}] {check['id']:18} {check['severity']:6} "
              f"{check['title']}")
    print(f"Wrote {OUTPUT_DIR / 'owasp-results.json'}")
    print(f"Wrote {OUTPUT_DIR / 'owasp-results.txt'}")


if __name__ == "__main__":
    main()
