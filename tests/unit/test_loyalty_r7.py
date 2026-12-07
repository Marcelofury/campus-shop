from unittest.mock import Mock

import pytest
from doubles import FakeInventory

from campusshop.coupons import CouponRepository
from campusshop.gateways import PaymentGateway
from campusshop.pricing import PricingCalculator
from campusshop.service import OrderService

CALC = PricingCalculator()
STUDENT_ID = "alice@stud.campus.edu"


def student_lines(units=10, price=10.00):
    return [(price, units)]


def build_service():
    inventory = FakeInventory({"AAA": {"price": 10.00, "stock": 1000}})
    return OrderService(Mock(spec=PaymentGateway), inventory, CouponRepository())


@pytest.mark.parametrize(
    "customer_type,customer_id,item_count,expected",
    [
        pytest.param("STUDENT", STUDENT_ID, 5, True, id="R7-eligible-exactly-5"),
        pytest.param("STUDENT", STUDENT_ID, 4, False, id="R7-ineligible-4-items"),
        pytest.param("STUDENT", STUDENT_ID, 6, True, id="R7-eligible-6-items"),
        pytest.param("STUDENT", "alice@campus.edu", 10, False, id="R7-ineligible-wrong-suffix"),
        pytest.param("STUDENT", "a@stud.campus.edu.evil", 10, False, id="R7-ineligible-lookalike-suffix"),
        pytest.param("STAFF", STUDENT_ID, 10, False, id="R7-ineligible-staff"),
        pytest.param("GUEST", STUDENT_ID, 10, False, id="R7-ineligible-guest"),
    ],
)
def test_loyalty_eligibility(customer_type, customer_id, item_count, expected):
    from campusshop.loyalty import LoyaltyDiscount

    assert LoyaltyDiscount().applies(customer_type, customer_id, item_count) is expected


def test_calculator_applies_loyalty_after_student_discount():
    pricing = CALC.calculate_total_with_loyalty(student_lines(10), "STUDENT", None)
    assert pricing.subtotal == 100.00
    assert pricing.customer_discount == 11.80
    assert pricing.shipping == 7.50
    assert pricing.total == 95.70


def test_calculator_loyalty_before_bulk20():
    pricing = CALC.calculate_total_with_loyalty(student_lines(25), "STUDENT", "BULK20")
    assert pricing.coupon_discount == 44.10
    assert pricing.shipping == 0.00
    assert pricing.total == 176.40


def test_calculator_loyalty_before_welcome5():
    pricing = CALC.calculate_total_with_loyalty(student_lines(10), "STUDENT", "WELCOME5")
    assert pricing.coupon_discount == 5.00
    assert pricing.total == 90.70


def test_create_order_applies_loyalty_for_eligible_student():
    service = build_service()
    order = service.create_order(
        STUDENT_ID, "STUDENT", [{"sku": "AAA", "quantity": 10}])
    assert order.pricing.total == 95.70


def test_create_order_skips_loyalty_for_non_student_id():
    service = build_service()
    order = service.create_order(
        "alice@campus.edu", "STUDENT", [{"sku": "AAA", "quantity": 10}])
    assert order.pricing.total == 97.50


def test_loyalty_counts_total_units_across_lines():
    service = build_service()
    items = [
        {"sku": "AAA", "quantity": 2},
        {"sku": "AAA", "quantity": 2},
        {"sku": "AAA", "quantity": 1},
    ]
    order = service.create_order(STUDENT_ID, "STUDENT", items)
    assert order.pricing.total == 51.60
