def test_health(client):
    assert client.get("/health").status_code == 200


def test_create_and_fetch_order(client, alice):
    body = {"customer_type": "GUEST", "items": [{"sku": "MUG", "quantity": 2}]}
    created = client.post("/orders", json=body, headers=alice)
    assert created.status_code == 201
    order_id = created.get_json()["id"]
    fetched = client.get(f"/orders/{order_id}", headers=alice)
    assert fetched.status_code == 200
    assert fetched.get_json()["status"] == "CREATED"
