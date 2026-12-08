import copy

import pytest

REQUIRED_ORDER_FIELDS = {
    "id": str,
    "customer_id": str,
    "customer_type": str,
    "items": list,
    "coupon": (str, type(None)),
    "pricing": dict,
    "status": str,
    "payment_ref": (str, type(None)),
}

REQUIRED_PRICING_FIELDS = {
    "subtotal": (int, float),
    "customer_discount": (int, float),
    "coupon_discount": (int, float),
    "shipping": (int, float),
    "total": (int, float),
}


def validate_order(payload):
    for field, expected in REQUIRED_ORDER_FIELDS.items():
        assert field in payload, f"missing field {field}"
        assert isinstance(payload[field], expected), f"wrong type for {field}"
    for field, expected in REQUIRED_PRICING_FIELDS.items():
        assert field in payload["pricing"], f"missing pricing field {field}"
        assert isinstance(payload["pricing"][field], expected), \
            f"wrong type for pricing.{field}"


def get_order_payload(client, alice):
    body = {"customer_type": "GUEST", "items": [{"sku": "MUG", "quantity": 2}]}
    created = client.post("/orders", json=body, headers=alice)
    order_id = created.get_json()["id"]
    return client.get(f"/orders/{order_id}", headers=alice).get_json()


def test_contract_get_order_matches_consumer_schema(client, alice):
    validate_order(get_order_payload(client, alice))


def test_contract_fails_when_field_is_renamed(client, alice):
    payload = get_order_payload(client, alice)
    renamed = copy.deepcopy(payload)
    renamed["state"] = renamed.pop("status")

    with pytest.raises(AssertionError):
        validate_order(renamed)
