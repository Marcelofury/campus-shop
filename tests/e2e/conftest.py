import threading
import time
import urllib.request

import pytest
from playwright.sync_api import sync_playwright
from werkzeug.serving import make_server

from campusshop.app import build_default_service, create_app


def _wait_until_ready(url, timeout=10.0):
    deadline = time.time() + timeout
    while time.time() < deadline:
        try:
            with urllib.request.urlopen(url) as response:
                if response.status == 200:
                    return
        except OSError:
            time.sleep(0.1)
    raise RuntimeError("application server did not start in time")


@pytest.fixture(scope="session")
def live_server():
    server = make_server("127.0.0.1", 0, create_app(build_default_service()))
    port = server.server_port
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    base_url = f"http://127.0.0.1:{port}"
    _wait_until_ready(f"{base_url}/health")
    yield base_url
    server.shutdown()
    thread.join(timeout=5)


@pytest.fixture(scope="session")
def browser():
    with sync_playwright() as playwright:
        browser = playwright.chromium.launch()
        yield browser
        browser.close()


@pytest.fixture
def page(browser):
    context = browser.new_context()
    page = context.new_page()
    yield page
    context.close()
