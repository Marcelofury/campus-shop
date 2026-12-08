import pytest

VALID_HEADERS = {"X-Customer-Id": "alice"}


def single_item(quantity):
    return [{"sku": "AAA", "quantity": quantity}]


def many_items(count):
    return [{"sku": "AAA", "quantity": 1} for _ in range(count)]


def post_order(client, items):
    body = {"customer_type": "GUEST", "items": items}
    return client.post("/orders", json=body, headers=VALID_HEADERS)


@pytest.mark.parametrize(
    "quantity",
    [
        pytest.param(-1, id="BVA-qty-minus1-invalid"),
        pytest.param(0, id="BVA-qty-0-invalid"),
        pytest.param(1, id="BVA-qty-1-valid-lower"),
        pytest.param(2, id="BVA-qty-2-valid-interior"),
        pytest.param(49, id="BVA-qty-49-valid"),
        pytest.param(50, id="BVA-qty-50-valid-upper", marks=pytest.mark.xfail(
            strict=True, reason="DEF-06: quantity 50 is rejected")),
        pytest.param(51, id="BVA-qty-51-invalid"),
    ],
)
def test_bva_quantity_boundaries(client, quantity):
    expected = 201 if 1 <= quantity <= 50 else 400
    assert post_order(client, single_item(quantity)).status_code == expected


@pytest.mark.parametrize(
    "quantity",
    [
        pytest.param(1.5, id="EP-qty-float-invalid"),
        pytest.param(True, id="EP-qty-bool-invalid"),
        pytest.param("2", id="EP-qty-string-invalid"),
    ],
)
def test_ep_quantity_wrong_type(client, quantity):
    assert post_order(client, single_item(quantity)).status_code == 400


@pytest.mark.parametrize(
    "count",
    [
        pytest.param(0, id="BVA-lineitems-0-invalid"),
        pytest.param(1, id="BVA-lineitems-1-valid-lower"),
        pytest.param(20, id="BVA-lineitems-20-valid-upper"),
        pytest.param(21, id="BVA-lineitems-21-invalid"),
    ],
)
def test_bva_line_item_count(client, count):
    expected = 201 if 1 <= count <= 20 else 400
    assert post_order(client, many_items(count)).status_code == expected
