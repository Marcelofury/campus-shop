from campusshop.pricing import PricingCalculator

CALC = PricingCalculator()


def test_branch_no_coupon_guest_charged_shipping():
    pricing = CALC.calculate_total([(10.00, 2)], "GUEST", None)
    assert pricing.subtotal == 20.00
    assert pricing.customer_discount == 0.00
    assert pricing.coupon_discount == 0.00
    assert pricing.shipping == 7.50
    assert pricing.total == 27.50


def test_branch_empty_lines_loop_not_taken():
    pricing = CALC.calculate_total([], "GUEST", None)
    assert pricing.subtotal == 0.00
    assert pricing.coupon_discount == 0.00
    assert pricing.shipping == 7.50
    assert pricing.total == 7.50


def test_branch_welcome5_clamps_negative_running_total():
    pricing = CALC.calculate_total([(3.00, 1)], "GUEST", "WELCOME5")
    assert pricing.subtotal == 3.00
    assert pricing.coupon_discount == 5.00
    assert pricing.shipping == 7.50
    assert pricing.total == 7.50


def test_branch_bulk20_above_threshold_free_shipping():
    pricing = CALC.calculate_total([(250.00, 1)], "GUEST", "BULK20")
    assert pricing.subtotal == 250.00
    assert pricing.coupon_discount == 50.00
    assert pricing.shipping == 0.00
    assert pricing.total == 200.00


def test_branch_bulk20_below_threshold_staff_free_shipping():
    pricing = CALC.calculate_total([(50.00, 1)], "STAFF", "BULK20")
    assert pricing.subtotal == 50.00
    assert pricing.coupon_discount == 0.00
    assert pricing.shipping == 0.00
