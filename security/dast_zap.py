import argparse
import json
import os
import shutil
import subprocess
import sys
import threading
import time
from datetime import datetime, timezone
from pathlib import Path

import requests
from werkzeug.serving import make_server

ROOT = Path(__file__).resolve().parent.parent
DEFAULT_OUT = ROOT / "reports" / "security"


def start_app():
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


def api_get(api_base, path, params=None, timeout=30):
    response = requests.get(api_base + path, params=params, timeout=timeout)
    response.raise_for_status()
    return response


def api_json(api_base, path, params=None):
    return api_get(api_base, path, params).json()


def wait_for_zap(api_base, timeout=180):
    deadline = time.time() + timeout
    last_error = None
    while time.time() < deadline:
        try:
            return api_json(api_base, "/JSON/core/view/version/")
        except requests.RequestException as exc:
            last_error = exc
            time.sleep(2)
    raise RuntimeError(f"ZAP API did not become ready: {last_error}")


def find_jar(zap_home):
    candidates = sorted(Path(zap_home).glob("zap-*.jar"))
    if not candidates:
        raise RuntimeError(f"no zap-*.jar found in {zap_home}")
    return candidates[-1]


def start_zap(zap_home, port, log_path):
    java = shutil.which("java")
    if java is None:
        raise RuntimeError("java was not found on PATH")
    jar = find_jar(zap_home)
    log = open(log_path, "w", encoding="utf-8")
    process = subprocess.Popen(
        [java, "-Xmx512m", "-jar", str(jar), "-daemon", "-host", "127.0.0.1",
         "-port", str(port), "-config", "api.disablekey=true"],
        cwd=str(Path(zap_home)),
        stdout=log,
        stderr=subprocess.STDOUT,
    )
    return process, log


def stop_zap(api_base, process, log):
    try:
        api_get(api_base, "/JSON/core/action/shutdown/", timeout=10)
    except requests.RequestException:
        pass
    try:
        process.wait(timeout=30)
    except subprocess.TimeoutExpired:
        process.terminate()
        try:
            process.wait(timeout=10)
        except subprocess.TimeoutExpired:
            process.kill()
    log.close()


def proxied_session(api_base):
    session = requests.Session()
    session.trust_env = False
    session.proxies.update({"http": api_base, "https": api_base})
    return session


def order_body():
    return {
        "customer_type": "STUDENT",
        "items": [{"sku": "NOTEBOOK", "quantity": 1}],
    }


def seed_traffic(session, target):
    events = []

    def send(method, path, customer=None, body=None):
        headers = {}
        if customer is not None:
            headers["X-Customer-Id"] = customer
        response = session.request(
            method, target + path, headers=headers, json=body, timeout=20
        )
        events.append({"method": method, "path": path, "status": response.status_code})
        try:
            return response.json()
        except ValueError:
            return {}

    send("GET", "/ui")
    send("GET", "/health")
    send("GET", "/products", "zap")
    send("GET", "/products")
    created = send("POST", "/orders", "zap", order_body())
    order_id = created.get("id")
    if order_id:
        send("GET", f"/orders/{order_id}", "zap")
        send("GET", f"/orders/{order_id}", "zap-other")
        send("POST", f"/orders/{order_id}/pay", "zap")
    sql_body = order_body()
    sql_body["coupon"] = "x' OR '1'='1"
    send("POST", "/orders", "zap", sql_body)
    send("GET", "/orders/ORD-9999", "zap")
    return events


def spider_and_wait(api_base, target, console):
    scan_id = api_json(
        api_base, "/JSON/spider/action/scan/", {"url": target + "/ui", "recurse": "true"}
    )["scan"]
    deadline = time.time() + 120
    while time.time() < deadline:
        status = int(api_json(
            api_base, "/JSON/spider/view/status/", {"scanId": scan_id}
        )["status"])
        if status >= 100:
            break
        time.sleep(1)
    console.append(f"spider {scan_id} finished at {status}%")


def wait_for_passive(api_base, console, timeout=180):
    deadline = time.time() + timeout
    remaining = None
    while time.time() < deadline:
        remaining = int(api_json(
            api_base, "/JSON/pscan/view/recordsToScan/"
        )["recordsToScan"])
        if remaining == 0:
            break
        time.sleep(1)
    console.append(f"passive scan finished, recordsToScan={remaining}")


def group_alerts(alerts):
    grouped = {}
    for alert in alerts:
        key = (alert.get("name"), alert.get("risk"), alert.get("confidence"))
        entry = grouped.setdefault(key, {
            "name": alert.get("name"),
            "risk": alert.get("risk"),
            "confidence": alert.get("confidence"),
            "count": 0,
            "urls": set(),
            "cweid": alert.get("cweid"),
            "wascid": alert.get("wascid"),
        })
        entry["count"] += 1
        entry["urls"].add(alert.get("url"))
    result = []
    for entry in grouped.values():
        entry["urls"] = sorted(entry["urls"])
        result.append(entry)
    result.sort(key=lambda item: (item["risk"] != "High", item["name"]))
    return result


def write_outputs(out_dir, target, version, alerts, grouped, events, console):
    raw = {
        "generated": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "target": target,
        "zap_version": version,
        "alert_instances": len(alerts),
        "alerts": alerts,
    }
    (out_dir / "zap-alerts.json").write_text(
        json.dumps(raw, indent=2) + "\n", encoding="utf-8"
    )
    summary = {
        "generated": raw["generated"],
        "target": target,
        "zap_version": version,
        "alert_instances": len(alerts),
        "unique_alerts": len(grouped),
        "alerts": grouped,
        "seeded_requests": events,
    }
    (out_dir / "zap-alerts-summary.json").write_text(
        json.dumps(summary, indent=2) + "\n", encoding="utf-8"
    )

    lines = [
        "# ZAP DAST alert summary",
        "",
        f"Generated: {raw['generated']}",
        f"Target: {target}",
        f"ZAP: {version}",
        f"Alert instances: {len(alerts)}",
        f"Unique alerts: {len(grouped)}",
        "",
        "| Alert | Risk | Confidence | Count | URLs |",
        "|---|---|---|---|---|",
    ]
    for item in grouped:
        urls = ", ".join(item["urls"])
        lines.append(
            f"| {item['name']} | {item['risk']} | {item['confidence']} | "
            f"{item['count']} | {urls} |"
        )
    lines.extend(["", "## Seeded requests", "", "| Method | Path | Status |", "|---|---|---|"])
    for event in events:
        lines.append(f"| {event['method']} | {event['path']} | {event['status']} |")
    lines.extend(["", "## Console", "", "```"])
    lines.extend(console)
    lines.extend(["```", ""])
    (out_dir / "zap-summary.md").write_text("\n".join(lines), encoding="utf-8")
    (out_dir / "zap-console.txt").write_text("\n".join(console) + "\n", encoding="utf-8")


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--zap-home", default=os.environ.get("ZAP_HOME"))
    parser.add_argument("--zap-port", type=int, default=8090)
    parser.add_argument("--out", default=str(DEFAULT_OUT))
    args = parser.parse_args()

    if not args.zap_home:
        raise SystemExit(
            "Set ZAP_HOME or pass --zap-home pointing at an extracted ZAP 2.17.x "
            "Crossplatform zip."
        )

    out_dir = Path(args.out)
    out_dir.mkdir(parents=True, exist_ok=True)
    api_base = f"http://127.0.0.1:{args.zap_port}"

    server, thread, target = start_app()
    log_path = out_dir / "zap-daemon.log"
    process, log = start_zap(args.zap_home, args.zap_port, log_path)
    console = [f"target={target}", f"zap_api={api_base}"]
    try:
        version = wait_for_zap(api_base)["version"]
        console.append(f"zap_version={version}")
        session = proxied_session(api_base)
        events = seed_traffic(session, target)
        for event in events:
            console.append(
                f"{event['method']} {event['path']} -> {event['status']}"
            )
        spider_and_wait(api_base, target, console)
        wait_for_passive(api_base, console)
        alerts = api_json(api_base, "/JSON/core/view/alerts/")["alerts"]
        grouped = group_alerts(alerts)
        console.append(f"alert_instances={len(alerts)} unique_alerts={len(grouped)}")

        try:
            html = api_get(
                api_base, "/OTHER/core/other/htmlreport/", timeout=60
            ).text
            (out_dir / "zap-report.html").write_text(html, encoding="utf-8")
        except requests.RequestException as exc:
            console.append(f"html report failed: {exc}")
        try:
            json_report = api_get(
                api_base, "/OTHER/core/other/jsonreport/", timeout=60
            ).text
            (out_dir / "zap-report.json").write_text(json_report, encoding="utf-8")
        except requests.RequestException as exc:
            console.append(f"json report failed: {exc}")

        write_outputs(out_dir, target, version, alerts, grouped, events, console)

        print(f"ZAP {version} on {target}: {len(alerts)} alert instances, "
              f"{len(grouped)} unique")
        for item in grouped:
            print(f"  {item['risk']:13} {item['name']} x{item['count']}")
        print(f"Wrote {out_dir / 'zap-report.html'}")
        print(f"Wrote {out_dir / 'zap-alerts.json'}")
        print(f"Wrote {out_dir / 'zap-summary.md'}")
    finally:
        stop_zap(api_base, process, log)
        server.shutdown()
        thread.join(timeout=5)


if __name__ == "__main__":
    main()
