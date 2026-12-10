import json
import sys
import tempfile
import threading
import time
from datetime import datetime, timezone
from pathlib import Path

import requests
from playwright.sync_api import sync_playwright
from werkzeug.serving import make_server

ROOT = Path(__file__).resolve().parent.parent
OUTPUT_DIR = ROOT / "reports" / "usability"
AXE_URL = "https://cdn.jsdelivr.net/npm/axe-core@4.10.2/axe.min.js"
AXE_TAGS = ["wcag2a", "wcag2aa", "wcag21a", "wcag21aa", "wcag22aa", "best-practice"]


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


def get_axe_script():
    path = Path(tempfile.gettempdir()) / "opencode" / "axe.min.js"
    path.parent.mkdir(parents=True, exist_ok=True)
    if not path.exists() or path.stat().st_size < 10000:
        response = requests.get(AXE_URL, timeout=30)
        response.raise_for_status()
        path.write_bytes(response.content)
    return path


def wait_for_catalogue(page):
    page.wait_for_function("document.querySelectorAll('#sku option').length > 0")


def summarize_violation(violation):
    nodes = []
    for node in violation["nodes"]:
        nodes.append({
            "target": node.get("target"),
            "html": node.get("html"),
            "failureSummary": node.get("failureSummary"),
        })
    return {
        "id": violation["id"],
        "impact": violation.get("impact"),
        "help": violation.get("help"),
        "description": violation.get("description"),
        "tags": violation.get("tags"),
        "nodes": nodes,
    }


def main():
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    axe_path = get_axe_script()
    server, thread, base_url = start_server()
    try:
        with sync_playwright() as playwright:
            browser = playwright.chromium.launch()
            desktop = browser.new_context(viewport={"width": 1280, "height": 800})
            page = desktop.new_page()
            page.goto(base_url + "/ui", wait_until="load")
            wait_for_catalogue(page)
            page.add_script_tag(path=str(axe_path))
            axe_raw = page.evaluate(
                """async (tags) => {
                    return await axe.run(document, {
                        runOnly: {type: 'tag', values: tags}
                    });
                }""",
                AXE_TAGS,
            )
            violations = [summarize_violation(item) for item in axe_raw["violations"]]
            axe_data = {
                "url": base_url + "/ui",
                "testEngine": axe_raw.get("testEngine"),
                "violations": violations,
                "incomplete": [summarize_violation(item) for item in axe_raw["incomplete"]],
                "counts": {
                    "violations": len(axe_raw["violations"]),
                    "passes": len(axe_raw["passes"]),
                    "incomplete": len(axe_raw["incomplete"]),
                    "inapplicable": len(axe_raw["inapplicable"]),
                },
            }
            (OUTPUT_DIR / "axe.json").write_text(
                json.dumps(axe_data, indent=2) + "\n", encoding="utf-8"
            )

            page.screenshot(path=str(OUTPUT_DIR / "desktop.png"), full_page=True)

            viewport_meta = page.evaluate(
                """() => {
                    const meta = document.querySelector('meta[name="viewport"]');
                    return meta ? meta.getAttribute('content') : null;
                }"""
            )
            coupon_field = page.evaluate(
                """() => {
                    const el = document.getElementById('coupon');
                    return {
                        labels: el.labels ? el.labels.length : 0,
                        ariaLabel: el.getAttribute('aria-label'),
                        placeholder: el.getAttribute('placeholder'),
                    };
                }"""
            )
            landmarks = page.evaluate(
                """() => ({
                    main: document.querySelector('main, [role="main"]') !== null,
                    ariaLive: document.querySelectorAll('[aria-live]').length,
                    buttons: Array.from(document.querySelectorAll('button'))
                        .map((button) => button.textContent.trim()),
                })"""
            )

            page.fill("#quantity", "0")
            page.click("#create-order-btn")
            page.wait_for_function(
                "document.getElementById('message').textContent.startsWith('Error')"
            )
            invalid_quantity_message = page.inner_text("#message")
            page.screenshot(
                path=str(OUTPUT_DIR / "error-invalid-quantity.png"), full_page=True
            )

            page.fill("#quantity", "1")
            page.fill("#coupon", "NOPE")
            page.click("#create-order-btn")
            page.wait_for_timeout(800)
            unknown_coupon_message = page.inner_text("#message")

            page.fill("#quantity", "1")
            page.fill("#coupon", "")
            post_statuses = []
            page.on(
                "response",
                lambda response: post_statuses.append(response.status)
                if response.request.method == "POST"
                and response.url.endswith("/orders")
                else None,
            )
            page.evaluate(
                """() => {
                    const button = document.getElementById('create-order-btn');
                    button.click();
                    button.click();
                }"""
            )
            page.wait_for_selector("#order-panel", state="visible")
            page.wait_for_timeout(1000)

            dialogs = []
            page.on("dialog", lambda dialog: (dialogs.append(dialog.message), dialog.dismiss()))
            status_before_cancel = page.inner_text("#order-status")
            page.click("#cancel-btn")
            page.wait_for_function(
                "document.getElementById('order-status').textContent === 'CANCELLED'"
            )
            status_after_cancel = page.inner_text("#order-status")
            page.screenshot(
                path=str(OUTPUT_DIR / "cancelled-order.png"), full_page=True
            )
            desktop.close()

            mobile = browser.new_context(
                viewport={"width": 375, "height": 812},
                is_mobile=True,
                has_touch=True,
                device_scale_factor=2,
            )
            mobile_page = mobile.new_page()
            mobile_page.goto(base_url + "/ui", wait_until="load")
            wait_for_catalogue(mobile_page)
            mobile_metrics = mobile_page.evaluate(
                """() => ({
                    innerWidth: window.innerWidth,
                    innerHeight: window.innerHeight,
                    screenWidth: window.screen.width,
                    clientWidth: document.documentElement.clientWidth,
                    scrollWidth: document.documentElement.scrollWidth,
                })"""
            )
            mobile_page.screenshot(
                path=str(OUTPUT_DIR / "mobile.png"), full_page=True
            )
            mobile.close()
            browser.close()
    finally:
        server.shutdown()
        thread.join(timeout=5)

    audit = {
        "generated": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "url": base_url + "/ui",
        "axe": axe_data["counts"],
        "testEngine": axe_data.get("testEngine"),
        "viewportMeta": viewport_meta,
        "couponField": coupon_field,
        "landmarks": landmarks,
        "errorMessages": {
            "invalidQuantity": invalid_quantity_message,
            "unknownCoupon": unknown_coupon_message,
        },
        "duplicateSubmit": {
            "postStatuses": post_statuses,
            "createdOrders": post_statuses.count(201),
        },
        "cancel": {
            "statusBefore": status_before_cancel,
            "statusAfter": status_after_cancel,
            "dialogs": dialogs,
        },
        "mobile": mobile_metrics,
        "screenshots": [
            "desktop.png",
            "mobile.png",
            "error-invalid-quantity.png",
            "cancelled-order.png",
        ],
    }
    (OUTPUT_DIR / "audit-summary.json").write_text(
        json.dumps(audit, indent=2) + "\n", encoding="utf-8"
    )

    lines = [
        "Automated accessibility check (axe-core)",
        f"Generated: {audit['generated']}",
        f"URL: {audit['url']}",
        f"Engine: {axe_data.get('testEngine')}",
        f"Violations: {axe_data['counts']['violations']}",
        "",
    ]
    for violation in violations:
        lines.append(f"[{violation['impact']}] {violation['id']}: {violation['help']}")
        for node in violation["nodes"]:
            lines.append(f"  target: {node['target']}")
            lines.append(f"  html: {node['html']}")
            lines.append(f"  {node['failureSummary']}")
        lines.append("")
    lines.extend([
        "Manual observations captured by the same run:",
        f"viewport meta: {viewport_meta}",
        f"coupon field: {json.dumps(coupon_field)}",
        f"landmarks: {json.dumps(landmarks)}",
        f"invalid quantity message: {invalid_quantity_message}",
        f"unknown coupon message: {unknown_coupon_message}",
        f"duplicate submit POST statuses: {post_statuses}",
        f"cancel dialogs: {dialogs}",
        f"cancel status: {status_before_cancel} -> {status_after_cancel}",
        f"mobile metrics: {json.dumps(mobile_metrics)}",
    ])
    (OUTPUT_DIR / "axe-summary.txt").write_text("\n".join(lines), encoding="utf-8")

    print(f"axe violations: {axe_data['counts']['violations']}")
    for violation in violations:
        print(f"  [{violation['impact']}] {violation['id']}: {violation['help']}")
    print(f"Wrote {OUTPUT_DIR / 'axe.json'}")
    print(f"Wrote {OUTPUT_DIR / 'audit-summary.json'}")
    print(f"Wrote {OUTPUT_DIR / 'axe-summary.txt'}")


if __name__ == "__main__":
    main()
