import pytest

from campusshop.pricing import PricingCalculator

CALC = PricingCalculator()


@pytest.mark.parametrize(
    "lines,expected_subtotal",
    [
        pytest.param([], 0.00, id="loop-zero-iterations"),
        pytest.param([(10.00, 1)], 10.00, id="loop-one-iteration"),
        pytest.param([(10.00, 2), (5.00, 3), (2.50, 4)], 45.00, id="loop-typical"),
        pytest.param([(10.00, 1)] * 19, 190.00, id="loop-19-below-maximum"),
        pytest.param([(10.00, 1)] * 20, 200.00, id="loop-20-maximum-legal-order"),
    ],
)
def test_accumulation_loop_iterations(lines, expected_subtotal):
    pricing = CALC.calculate_total(lines, "GUEST", None)
    assert pricing.subtotal == expected_subtotal
