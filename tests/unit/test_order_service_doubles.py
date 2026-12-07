from unittest.mock import Mock

import pytest
from doubles import FakeInventory, StubInventory

from campusshop.coupons import CouponRepository
from campusshop.errors import OutOfStockError, PaymentDeclined
from campusshop.gateways import PaymentGateway
from campusshop.models import CREATED, PAID
from campusshop.service import OrderService

MUG_CATALOG = {"MUG": {"price": 8.50, "stock": 200}}


@pytest.fixture
def gateway():
    mock = Mock(spec=PaymentGateway)
    mock.charge.return_value = "pay_ref"
    return mock


def build_service(inventory, gateway):
    return OrderService(gateway, inventory, CouponRepository())


def make_order(service, quantity=2):
    return service.create_order(
        "alice", "GUEST", [{"sku": "MUG", "quantity": quantity}])


def test_pay_charges_once_with_correct_amount(gateway):
    service = build_service(FakeInventory(MUG_CATALOG), gateway)
    order = make_order(service)

    paid = service.pay(order.id, "alice")

    assert paid.status == PAID
    gateway.charge.assert_called_once_with(order.id, order.pricing.total)


def test_pay_reduces_stock_for_each_item(gateway):
    inventory = FakeInventory(MUG_CATALOG)
    service = build_service(inventory, gateway)
    order = make_order(service, quantity=2)

    service.pay(order.id, "alice")

    assert inventory.get_stock("MUG") == 198
    assert ("MUG", 2) in inventory.reductions


def test_pay_out_of_stock_does_not_charge(gateway):
    inventory = StubInventory(prices={"MUG": 8.50}, stocks={"MUG": 0})
    service = build_service(inventory, gateway)
    order = make_order(service, quantity=2)

    with pytest.raises(OutOfStockError):
        service.pay(order.id, "alice")

    gateway.charge.assert_not_called()
    assert order.status == CREATED


def test_pay_declined_payment_leaves_order_created(gateway):
    inventory = FakeInventory(MUG_CATALOG)
    service = build_service(inventory, gateway)
    order = make_order(service, quantity=2)
    gateway.charge.side_effect = PaymentDeclined("declined")

    with pytest.raises(PaymentDeclined):
        service.pay(order.id, "alice")

    gateway.charge.assert_called_once()
    assert order.status == CREATED
    assert inventory.get_stock("MUG") == 200


@pytest.mark.xfail(strict=True,
                   reason="DEF R5: cancelling a PAID order does not call refund")
def test_cancel_paid_order_calls_refund(gateway):
    service = build_service(FakeInventory(MUG_CATALOG), gateway)
    order = make_order(service)
    paid = service.pay(order.id, "alice")

    service.cancel(order.id, "alice")

    gateway.refund.assert_called_once_with(paid.payment_ref, paid.pricing.total)


@pytest.mark.xfail(strict=True,
                   reason="DEF R6: a single-unit out-of-stock item is not blocked")
def test_pay_single_out_of_stock_item_is_rejected(gateway):
    inventory = StubInventory(prices={"MUG": 8.50}, stocks={"MUG": 0})
    service = build_service(inventory, gateway)
    order = make_order(service, quantity=1)

    with pytest.raises(OutOfStockError):
        service.pay(order.id, "alice")
