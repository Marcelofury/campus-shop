from unittest.mock import Mock

import pytest
from doubles import FakeInventory, StubInventory

from campusshop.coupons import CouponRepository
from campusshop.errors import ValidationError
from campusshop.gateways import PaymentGateway
from campusshop.models import CANCELLED, DELIVERED, PAID, SHIPPED
from campusshop.pricing import PricingCalculator
from campusshop.service import OrderService

CALC = PricingCalculator()
CATALOG = {"MUG": {"price": 8.50, "stock": 200}}


def build_service(inventory=None, gateway=None):
    gateway = gateway or Mock(spec=PaymentGateway)
    gateway.charge.return_value = "pay_ref"
    return OrderService(gateway, inventory or FakeInventory(CATALOG),
                        CouponRepository())


def create(service, quantity=1, customer_id="alice", customer_type="GUEST",
           items=None, coupon=None):
    items = items or [{"sku": "MUG", "quantity": quantity}]
    return service.create_order(customer_id, customer_type, items, coupon)


def test_bulk20_applies_just_above_200_boundary():
    pricing = CALC.calculate_total([(10.04, 20)], "GUEST", "BULK20")
    assert pricing.subtotal == 200.80
    assert pricing.coupon_discount == 40.16
    assert pricing.total == 160.64


def test_loyalty_bulk20_applies_at_exact_200():
    pricing = CALC.calculate_total_with_loyalty(
        [(10.00, 20)], "STUDENT", "BULK20")
    assert pricing.subtotal == 200.00
    assert pricing.coupon_discount == 35.28
    assert pricing.total == 141.12


def test_valid_coupon_is_applied_and_marked_used():
    repo = CouponRepository()
    service = OrderService(
        Mock(spec=PaymentGateway), FakeInventory(CATALOG), repo)

    order = create(service, quantity=2, coupon="WELCOME5")

    assert order.coupon == "WELCOME5"
    assert order.pricing.coupon_discount == 5.00
    assert repo.has_used("alice", "WELCOME5") is True


def test_order_ids_start_at_1001_and_increment():
    service = build_service()

    first = create(service)
    second = create(service)

    assert first.id == "ORD-1001"
    assert second.id == "ORD-1002"


def test_order_records_unit_price_for_each_item():
    service = build_service()

    order = create(service, quantity=2)

    assert order.items == [
        {"sku": "MUG", "quantity": 2, "unit_price": 8.50},
    ]


def test_twenty_line_items_are_accepted():
    service = build_service()
    items = [{"sku": "MUG", "quantity": 1} for _ in range(20)]

    order = create(service, items=items)

    assert len(order.items) == 20


def test_item_with_non_string_sku_is_rejected():
    service = build_service()

    with pytest.raises(ValidationError, match="each item needs a sku"):
        service.create_order(
            "alice", "GUEST", [{"sku": 123, "quantity": 1}])


def test_pay_allows_buying_the_entire_stock():
    inventory = StubInventory(prices={"MUG": 8.50}, stocks={"MUG": 2})
    gateway = Mock(spec=PaymentGateway)
    gateway.charge.return_value = "pay_ref"
    service = OrderService(gateway, inventory, CouponRepository())
    order = create(service, quantity=2)

    paid = service.pay(order.id, "alice")

    assert paid.status == PAID
    gateway.charge.assert_called_once_with(order.id, order.pricing.total)


def test_ship_after_payment_sets_shipped():
    service = build_service()
    order = create(service)
    service.pay(order.id, "alice")

    assert service.ship(order.id).status == SHIPPED


def test_deliver_after_ship_sets_delivered():
    service = build_service()
    order = create(service)
    service.pay(order.id, "alice")
    service.ship(order.id)

    assert service.deliver(order.id).status == DELIVERED


def test_cancel_created_order_sets_cancelled():
    service = build_service()
    order = create(service)

    assert service.cancel(order.id, "alice").status == CANCELLED
