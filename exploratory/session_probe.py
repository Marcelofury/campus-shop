import json
import sys
import threading
import time
from datetime import datetime, timezone
from pathlib import Path

import requests
from playwright.sync_api import sync_playwright
from werkzeug.serving import make_server

ROOT = Path(__file__).resolve().parent.parent
OUTPUT_DIR = ROOT / "reports" / "exploratory"


def start_server(service=None):
    sys.path.insert(0, str(ROOT / "src"))
    from campusshop.app import build_default_service, create_app

    server = make_server("127.0.0.1", 0, create_app(service or build_default_service()))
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


def request(base_url, method, path, customer=None, body=None):
    headers = {}
    if customer is not None:
        headers["X-Customer-Id"] = customer
    if body is not None:
        headers["Content-Type"] = "application/json"
    response = requests.request(
        method, base_url + path, headers=headers, json=body, timeout=10
    )
    try:
        payload = response.json()
    except ValueError:
        payload = response.text[:500]
    return {"status": response.status_code, "body": payload}


def stock_for(body, sku):
    if isinstance(body, list):
        for product in body:
            if product.get("sku") == sku:
                return product.get("stock")
    return None


def api_probes(base_url):
    before = request(base_url, "GET", "/products", "explorer")
    items = [{"sku": "CAP", "quantity": 1} for _ in range(20)]
    created = request(
        base_url, "POST", "/orders", "explorer",
        {"customer_type": "GUEST", "items": items},
    )
    order_id = created["body"]["id"] if created["status"] == 201 else None
    paid = request(base_url, "POST", f"/orders/{order_id}/pay", "explorer") \
        if order_id else {"status": None, "body": None}
    after = request(base_url, "GET", "/products", "explorer")
    duplicate_lines = {
        "scenario": "20 duplicate CAP lines, quantity 1 each; CAP stock is 0",
        "items": items,
        "order_status": created["status"],
        "order_id": order_id,
        "pay_status": paid["status"],
        "cap_stock_before": stock_for(before["body"], "CAP"),
        "cap_stock_after": stock_for(after["body"], "CAP"),
        "total": paid["body"].get("pricing", {}).get("total")
        if isinstance(paid["body"], dict) else None,
    }

    bulk = request(
        base_url, "POST", "/orders", "explorer",
        {"customer_type": "GUEST", "items": [{"sku": "NOTEBOOK", "quantity": 1}],
         "coupon": "BULK20"},
    )
    bulk_probe = {
        "scenario": "BULK20 on a 4.00 subtotal (below the 200.00 threshold)",
        "status": bulk["status"],
        "coupon": bulk["body"].get("coupon") if isinstance(bulk["body"], dict) else None,
        "pricing": bulk["body"].get("pricing") if isinstance(bulk["body"], dict) else None,
    }

    welcome = request(
        base_url, "POST", "/orders", "explorer",
        {"customer_type": "GUEST", "items": [{"sku": "NOTEBOOK", "quantity": 1}],
         "coupon": "WELCOME5"},
    )
    welcome_probe = {
        "scenario": "WELCOME5 on a 4.00 subtotal; flat 5.00 discount exceeds subtotal",
        "status": welcome["status"],
        "pricing": welcome["body"].get("pricing") if isinstance(welcome["body"], dict) else None,
    }

    return {
        "duplicate_line_stock": duplicate_lines,
        "bulk20_below_threshold": bulk_probe,
        "welcome5_low_subtotal": welcome_probe,
    }


def isolated_duplicate_lines_probe():
    sys.path.insert(0, str(ROOT / "src"))
    from campusshop.coupons import CouponRepository
    from campusshop.gateways import InMemoryInventory, SimulatedPaymentGateway
    from campusshop.service import OrderService

    inventory = InMemoryInventory()
    inventory._catalog["NOTEBOOK"]["stock"] = 5
    service = OrderService(
        SimulatedPaymentGateway(), inventory, CouponRepository()
    )
    server, thread, base_url = start_server(service)
    try:
        before = request(base_url, "GET", "/products", "explorer")
        items = [{"sku": "NOTEBOOK", "quantity": 2} for _ in range(20)]
        created = request(
            base_url, "POST", "/orders", "explorer",
            {"customer_type": "GUEST", "items": items},
        )
        order_id = created["body"]["id"] if created["status"] == 201 else None
        paid = request(base_url, "POST", f"/orders/{order_id}/pay", "explorer") \
            if order_id else {"status": None, "body": None}
        after = request(base_url, "GET", "/products", "explorer")
        return {
            "scenario": "20 duplicate NOTEBOOK lines of quantity 2 against stock 5",
            "order_status": created["status"],
            "order_id": order_id,
            "pay_status": paid["status"],
            "stock_before": stock_for(before["body"], "NOTEBOOK"),
            "stock_after": stock_for(after["body"], "NOTEBOOK"),
            "total": paid["body"].get("pricing", {}).get("total")
            if isinstance(paid["body"], dict) else None,
        }
    finally:
        server.shutdown()
        thread.join(timeout=5)


def ui_probe(base_url):
    with sync_playwright() as playwright:
        browser = playwright.chromium.launch()
        context = browser.new_context(viewport={"width": 1280, "height": 800})
        page = context.new_page()
        page.goto(base_url + "/ui", wait_until="load")
        page.wait_for_function("document.querySelectorAll('#sku option').length > 0")
        page.select_option("#sku", "NOTEBOOK")
        page.fill("#quantity", "1")
        page.click("#create-order-btn")
        page.wait_for_selector("#order-panel", state="visible")
        page.click("#pay-btn")
        page.wait_for_function(
            "document.getElementById('order-status').textContent === 'PAID'"
        )
        page.click("#cancel-btn")
        page.wait_for_function(
            "document.getElementById('order-status').textContent === 'CANCELLED'"
        )
        button_state = page.evaluate(
            """() => ({
                payDisabled: document.getElementById('pay-btn').disabled,
                cancelDisabled: document.getElementById('cancel-btn').disabled,
                payVisible: document.getElementById('pay-btn').offsetParent !== null,
                cancelVisible: document.getElementById('cancel-btn').offsetParent !== null,
            })"""
        )
        page.click("#pay-btn")
        page.wait_for_timeout(800)
        message_after_cancel_pay = page.inner_text("#message")
        page.screenshot(
            path=str(OUTPUT_DIR / "terminal-cancelled.png"), full_page=True
        )
        context.close()
        browser.close()
    return {
        "scenario": "Click Pay after the order has been cancelled",
        "status_after_cancel": "CANCELLED",
        "button_state": button_state,
        "message": message_after_cancel_pay,
    }


def main():
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    server, thread, base_url = start_server()
    try:
        api = api_probes(base_url)
        isolated = isolated_duplicate_lines_probe()
        ui = ui_probe(base_url)
    finally:
        server.shutdown()
        thread.join(timeout=5)

    payload = {
        "generated": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "base_url": base_url,
        "api": {**api, "duplicate_line_stock_isolated": isolated},
        "ui": ui,
    }
    (OUTPUT_DIR / "session-probes.json").write_text(
        json.dumps(payload, indent=2) + "\n", encoding="utf-8"
    )
    print(json.dumps(payload, indent=2))
    print(f"Wrote {OUTPUT_DIR / 'session-probes.json'}")
    print(f"Wrote {OUTPUT_DIR / 'terminal-cancelled.png'}")


if __name__ == "__main__":
    main()
