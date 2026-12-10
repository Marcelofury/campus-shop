"""Locust workload for CampusShop (Task 9).

Targets ``POST /orders`` and ``GET /orders/{id}`` on a local instance only.

Run from the repository root with the app on 127.0.0.1:5000:

    $env:PERF_PROFILE = "load"
    .venv/Scripts/locust.exe -f perf/locustfile.py --headless `
        --host http://127.0.0.1:5000 --csv reports/perf/load --html reports/perf/load.html

Profiles (``PERF_PROFILE``):
    smoke   - 5 users, 10 s (sanity check of the script)
    load    - 50 users, 150 s, 5 users/s ramp (expected peak)
    stress  - 20 -> 400 users in 20 s steps, until degradation

The mix is 80% reads (GET) and 20% writes (POST), matching a storefront where
most visitors browse an order while a minority places a new one.
"""

import os
import random
import uuid

from locust import HttpUser, LoadTestShape, between, task

SKUS = ("NOTEBOOK", "MUG", "TSHIRT")
CUSTOMER_TYPES = ("GUEST", "STUDENT", "STAFF")
THINK_TIME = (1, 3)  # seconds


def _items(customer_type):
    """A small, valid cart; STUDENT carts trend larger to hit the R7 path."""
    line_count = random.randint(2, 3) if customer_type == "STUDENT" else random.randint(1, 3)
    low, high = (2, 4) if customer_type == "STUDENT" else (1, 4)
    return [
        {"sku": random.choice(SKUS), "quantity": random.randint(low, high)}
        for _ in range(line_count)
    ]


def _payload(customer_type):
    """Return a valid POST /orders body.

    About 30% of writes carry a coupon so the SQLite usage path is exercised;
    BULK20 uses a subtotal above 200.00 to stay semantically valid.
    """
    roll = random.random()
    if roll < 0.70:
        return {"customer_type": customer_type, "items": _items(customer_type),
                "coupon": None}
    if roll < 0.85:
        return {"customer_type": customer_type, "items": _items(customer_type),
                "coupon": "WELCOME5"}
    return {"customer_type": customer_type,
            "items": [{"sku": "TSHIRT", "quantity": 15}],
            "coupon": "BULK20"}


class OrderUser(HttpUser):
    """One simulated shopper: read an existing order, occasionally create one."""

    wait_time = between(*THINK_TIME)

    def on_start(self):
        self.user_key = uuid.uuid4().hex[:10]
        self.customer_type = random.choice(CUSTOMER_TYPES)
        suffix = "@stud.campus.edu" if self.customer_type == "STUDENT" else ""
        self.customer_id = f"perf-{self.user_key}{suffix}"
        self.headers = {"X-Customer-Id": self.customer_id}
        self.order_id = None
        self._create_order()

    def _create_order(self):
        with self.client.post(
            "/orders",
            json=_payload(self.customer_type),
            headers=self.headers,
            name="POST /orders",
            catch_response=True,
        ) as response:
            if response.status_code == 201:
                self.order_id = response.json()["id"]
                response.success()
            else:
                response.failure(
                    f"create failed: {response.status_code} {response.text[:120]}"
                )

    @task(4)
    def read_order(self):
        if self.order_id is None:
            self._create_order()
            return
        self.client.get(
            f"/orders/{self.order_id}",
            headers=self.headers,
            name="GET /orders/{id}",
        )

    @task(1)
    def write_order(self):
        self._create_order()


class CampusShopLoadShape(LoadTestShape):
    """Select the run profile with the ``PERF_PROFILE`` environment variable."""

    def tick(self):
        elapsed = self.get_run_time()
        profile = os.getenv("PERF_PROFILE", "load").lower()

        if profile == "smoke":
            return (5, 2) if elapsed < 10 else None

        if profile == "stress":
            stages = (
                (20, 20, 5),
                (40, 50, 10),
                (60, 100, 20),
                (80, 200, 40),
                (100, 300, 60),
                (120, 400, 80),
            )
            for end, users, spawn_rate in stages:
                if elapsed < end:
                    return users, spawn_rate
            return None

        return (50, 5) if elapsed < 150 else None
