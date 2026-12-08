from campusshop.errors import PaymentDeclined, PaymentTimeout

DEFAULT_BODY = {"customer_type": "GUEST", "items": [{"sku": "MUG", "quantity": 2}]}


def create_order(client, alice):
    return client.post("/orders", json=DEFAULT_BODY, headers=alice)


def create_and_get_id(client, alice):
    response = create_order(client, alice)
    assert response.status_code == 201
    return response.get_json()["id"]


def test_create_order_returns_201(client, alice):
    response = create_order(client, alice)
    body = response.get_json()
    assert response.status_code == 201
    assert body["id"].startswith("ORD-")
    assert body["status"] == "CREATED"
    assert body["items"][0]["sku"] == "MUG"
    assert set(body["pricing"]) >= {
        "subtotal", "customer_discount", "coupon_discount", "shipping", "total"}


def test_get_order_returns_created_order(client, alice):
    order_id = create_and_get_id(client, alice)
    response = client.get(f"/orders/{order_id}", headers=alice)
    assert response.status_code == 200
    assert response.get_json()["id"] == order_id
    assert response.get_json()["status"] == "CREATED"


def test_pay_order_transitions_to_paid(client, alice):
    order_id = create_and_get_id(client, alice)
    response = client.post(f"/orders/{order_id}/pay", headers=alice)
    assert response.status_code == 200
    assert response.get_json()["status"] == "PAID"
    assert response.get_json()["payment_ref"] is not None


def test_ship_paid_order(client, alice):
    order_id = create_and_get_id(client, alice)
    assert client.post(f"/orders/{order_id}/pay", headers=alice).status_code == 200
    response = client.post(f"/orders/{order_id}/ship", headers=alice)
    assert response.status_code == 200
    assert response.get_json()["status"] == "SHIPPED"


def test_full_lifecycle_to_delivered(client, alice):
    order_id = create_and_get_id(client, alice)
    assert client.post(f"/orders/{order_id}/pay", headers=alice).status_code == 200
    assert client.post(f"/orders/{order_id}/ship", headers=alice).status_code == 200
    response = client.post(f"/orders/{order_id}/deliver", headers=alice)
    assert response.status_code == 200
    assert response.get_json()["status"] == "DELIVERED"


def test_cancel_created_order(client, alice):
    order_id = create_and_get_id(client, alice)
    response = client.post(f"/orders/{order_id}/cancel", headers=alice)
    assert response.status_code == 200
    assert response.get_json()["status"] == "CANCELLED"


def test_invalid_body_returns_400(client, alice):
    response = client.post("/orders", json={}, headers=alice)
    assert response.status_code == 400


def test_unknown_coupon_returns_400(client, alice):
    body = {
        "customer_type": "GUEST",
        "items": [{"sku": "MUG", "quantity": 1}],
        "coupon": "NOPE",
    }
    response = client.post("/orders", json=body, headers=alice)
    assert response.status_code == 400


def test_missing_auth_header_returns_401(client):
    response = client.get("/orders/ORD-1234")
    assert response.status_code == 401


def test_get_unknown_order_returns_404(client, alice):
    response = client.get("/orders/ORD-9999", headers=alice)
    assert response.status_code == 404


def test_ship_before_pay_returns_409(client, alice):
    order_id = create_and_get_id(client, alice)
    response = client.post(f"/orders/{order_id}/ship", headers=alice)
    assert response.status_code == 409


def test_double_pay_returns_409(client, alice):
    order_id = create_and_get_id(client, alice)
    assert client.post(f"/orders/{order_id}/pay", headers=alice).status_code == 200
    assert client.post(f"/orders/{order_id}/pay", headers=alice).status_code == 409


def test_payment_timeout_returns_504_and_order_stays_created(client, alice, gateway):
    order_id = create_and_get_id(client, alice)
    gateway.fail_with = PaymentTimeout("gateway timeout")

    response = client.post(f"/orders/{order_id}/pay", headers=alice)

    assert response.status_code == 504
    fetched = client.get(f"/orders/{order_id}", headers=alice)
    assert fetched.get_json()["status"] == "CREATED"


def test_payment_declined_returns_402_and_order_stays_created(client, alice, gateway):
    order_id = create_and_get_id(client, alice)
    gateway.fail_with = PaymentDeclined("declined")

    response = client.post(f"/orders/{order_id}/pay", headers=alice)

    assert response.status_code == 402
    fetched = client.get(f"/orders/{order_id}", headers=alice)
    assert fetched.get_json()["status"] == "CREATED"
