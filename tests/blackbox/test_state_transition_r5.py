import pytest

HEADERS = {"X-Customer-Id": "alice"}


def create_order(client):
    response = client.post(
        "/orders",
        json={"customer_type": "GUEST", "items": [{"sku": "BBB", "quantity": 2}]},
        headers=HEADERS,
    )
    assert response.status_code == 201, response.get_json()
    return response.get_json()


def pay(client, order_id):
    return client.post(f"/orders/{order_id}/pay", headers=HEADERS)


def ship(client, order_id):
    return client.post(f"/orders/{order_id}/ship", headers=HEADERS)


def deliver(client, order_id):
    return client.post(f"/orders/{order_id}/deliver", headers=HEADERS)


def cancel(client, order_id):
    return client.post(f"/orders/{order_id}/cancel", headers=HEADERS)


def test_st_created_to_paid(client):
    order = create_order(client)
    response = pay(client, order["id"])
    assert response.status_code == 200
    assert response.get_json()["status"] == "PAID"


def test_st_created_to_cancelled(client):
    order = create_order(client)
    response = cancel(client, order["id"])
    assert response.status_code == 200
    assert response.get_json()["status"] == "CANCELLED"


def test_st_paid_to_shipped(client):
    order = create_order(client)
    assert pay(client, order["id"]).status_code == 200
    response = ship(client, order["id"])
    assert response.status_code == 200
    assert response.get_json()["status"] == "SHIPPED"


@pytest.mark.xfail(strict=True,
                   reason="DEF-07: cancelling a PAID order does not refund")
def test_st_paid_to_cancelled_calls_refund(client, gateway):
    order = create_order(client)
    pay_response = pay(client, order["id"])
    assert pay_response.status_code == 200

    response = cancel(client, order["id"])
    assert response.status_code == 200
    assert response.get_json()["status"] == "CANCELLED"

    assert len(gateway.charges) == 1
    payment_ref, charged_amount = gateway.charges[0]
    assert gateway.refunds == [(payment_ref, charged_amount)]


def test_st_shipped_to_delivered(client):
    order = create_order(client)
    assert pay(client, order["id"]).status_code == 200
    assert ship(client, order["id"]).status_code == 200
    response = deliver(client, order["id"])
    assert response.status_code == 200
    assert response.get_json()["status"] == "DELIVERED"


def test_st_ship_from_created_is_invalid(client):
    order = create_order(client)
    assert ship(client, order["id"]).status_code == 409


def test_st_deliver_from_paid_is_invalid(client):
    order = create_order(client)
    assert pay(client, order["id"]).status_code == 200
    assert deliver(client, order["id"]).status_code == 409


def test_st_double_pay_is_invalid(client):
    order = create_order(client)
    assert pay(client, order["id"]).status_code == 200
    assert pay(client, order["id"]).status_code == 409


@pytest.mark.xfail(strict=True,
                   reason="DEF-08: cancellation from SHIPPED is allowed")
def test_st_cancel_from_shipped_is_invalid(client):
    order = create_order(client)
    assert pay(client, order["id"]).status_code == 200
    assert ship(client, order["id"]).status_code == 200
    assert cancel(client, order["id"]).status_code == 409


def test_st_cancel_from_delivered_is_invalid(client):
    order = create_order(client)
    assert pay(client, order["id"]).status_code == 200
    assert ship(client, order["id"]).status_code == 200
    assert deliver(client, order["id"]).status_code == 200
    assert cancel(client, order["id"]).status_code == 409


def test_st_pay_from_cancelled_is_invalid(client):
    order = create_order(client)
    assert cancel(client, order["id"]).status_code == 200
    assert pay(client, order["id"]).status_code == 409


def test_st_double_cancel_is_invalid(client):
    order = create_order(client)
    assert cancel(client, order["id"]).status_code == 200
    assert cancel(client, order["id"]).status_code == 409
