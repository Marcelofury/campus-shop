import pytest

HEADERS = {"X-Customer-Id": "alice"}


def create(client, customer_type, items, coupon=None):
    body = {"customer_type": customer_type, "items": items}
    if coupon is not None:
        body["coupon"] = coupon
    response = client.post("/orders", json=body, headers=HEADERS)
    assert response.status_code == 201, response.get_json()
    return response.get_json()["pricing"]


def buy(quantity, sku="AAA"):
    return [{"sku": sku, "quantity": quantity}]


STAFF_RATE = pytest.mark.xfail(
    strict=True, reason="DEF-01: STAFF discount is 5% instead of 15%")
COUPON_ORDER = pytest.mark.xfail(
    strict=True, reason="DEF-02: coupon applied before the customer discount")

CASES = [
    pytest.param("GUEST", None, 9, 90.00, 0.00, 0.00, 7.50, 97.50, id="DT-R1-guest-none"),
    pytest.param("STUDENT", None, 9, 90.00, 9.00, 0.00, 7.50, 88.50, id="DT-R2-student-none"),
    pytest.param("STAFF", None, 9, 90.00, 13.50, 0.00, 0.00, 76.50,
                 id="DT-R3-staff-none", marks=STAFF_RATE),
    pytest.param("GUEST", "WELCOME5", 9, 90.00, 0.00, 5.00, 7.50, 92.50, id="DT-R4-guest-welcome5"),
    pytest.param("STUDENT", "WELCOME5", 9, 90.00, 9.00, 5.00, 7.50, 83.50,
                 id="DT-R5-student-welcome5", marks=COUPON_ORDER),
    pytest.param("STAFF", "WELCOME5", 9, 90.00, 13.50, 5.00, 0.00, 71.50,
                 id="DT-R6-staff-welcome5", marks=STAFF_RATE),
    pytest.param("GUEST", "BULK20", 9, 90.00, 0.00, 0.00, 7.50, 97.50, id="DT-R7-guest-bulk20-below"),
    pytest.param("STUDENT", "BULK20", 9, 90.00, 9.00, 0.00, 7.50, 88.50, id="DT-R8-student-bulk20-below"),
    pytest.param("STAFF", "BULK20", 9, 90.00, 13.50, 0.00, 0.00, 76.50,
                 id="DT-R9-staff-bulk20-below", marks=STAFF_RATE),
    pytest.param("GUEST", "BULK20", 25, 250.00, 0.00, 50.00, 0.00, 200.00, id="DT-R10-guest-bulk20-above"),
    pytest.param("STUDENT", "BULK20", 25, 250.00, 25.00, 45.00, 0.00, 180.00,
                 id="DT-R11-student-bulk20-above", marks=COUPON_ORDER),
    pytest.param("STAFF", "BULK20", 25, 250.00, 37.50, 42.50, 0.00, 170.00,
                 id="DT-R12-staff-bulk20-above", marks=STAFF_RATE),
]


@pytest.mark.parametrize(
    "customer_type,coupon,quantity,subtotal,customer_discount,coupon_discount,shipping,total",
    CASES,
)
def test_decision_table_pricing(
    client,
    customer_type,
    coupon,
    quantity,
    subtotal,
    customer_discount,
    coupon_discount,
    shipping,
    total,
):
    pricing = create(client, customer_type, buy(quantity), coupon)
    assert pricing["subtotal"] == subtotal
    assert pricing["customer_discount"] == customer_discount
    assert pricing["coupon_discount"] == coupon_discount
    assert pricing["shipping"] == shipping
    assert pricing["total"] == total


@pytest.mark.xfail(strict=True,
                   reason="DEF-03: BULK20 uses >200 instead of >=200")
def test_bva_bulk20_threshold_exact_200_is_eligible(client):
    pricing = create(client, "GUEST", buy(20), "BULK20")
    assert pricing["coupon_discount"] == 40.00
    assert pricing["total"] == 160.00


def test_bva_bulk20_threshold_below_200_not_eligible(client):
    items = [{"sku": "AAA", "quantity": 19}, {"sku": "BBB", "quantity": 1}]
    pricing = create(client, "GUEST", items, "BULK20")
    assert pricing["subtotal"] == 195.00
    assert pricing["coupon_discount"] == 0.00
    assert pricing["total"] == 195.00


@pytest.mark.xfail(strict=True,
                   reason="DEF-04: shipping uses >100 instead of >=100")
def test_bva_shipping_threshold_exact_100_is_free(client):
    pricing = create(client, "GUEST", buy(10))
    assert pricing["subtotal"] == 100.00
    assert pricing["shipping"] == 0.00
    assert pricing["total"] == 100.00


def test_bva_shipping_threshold_below_100_is_charged(client):
    items = [{"sku": "AAA", "quantity": 9}, {"sku": "BBB", "quantity": 1}]
    pricing = create(client, "GUEST", items)
    assert pricing["subtotal"] == 95.00
    assert pricing["shipping"] == 7.50
    assert pricing["total"] == 102.50


@pytest.mark.xfail(strict=True,
                   reason="DEF-05: WELCOME5 single-use is not enforced")
def test_r3_welcome5_only_once_per_customer(client):
    first = client.post(
        "/orders",
        json={"customer_type": "GUEST", "items": buy(2), "coupon": "WELCOME5"},
        headers=HEADERS,
    )
    assert first.status_code == 201
    second = client.post(
        "/orders",
        json={"customer_type": "GUEST", "items": buy(2), "coupon": "WELCOME5"},
        headers=HEADERS,
    )
    assert second.status_code == 400
