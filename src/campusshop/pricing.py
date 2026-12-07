from dataclasses import dataclass

from .loyalty import LoyaltyDiscount

DISCOUNT_RATES = {"GUEST": 0.0, "STUDENT": 0.10, "STAFF": 0.05}
LOYALTY = LoyaltyDiscount()


@dataclass(frozen=True)
class Pricing:
    subtotal: float
    customer_discount: float
    coupon_discount: float
    shipping: float
    total: float


class PricingCalculator:
    def calculate_total(self, lines, customer_type, coupon=None) -> Pricing:
        """lines is a list of (unit_price, quantity) tuples."""
        subtotal = 0.0
        for unit_price, quantity in lines:
            subtotal += unit_price * quantity

        running = subtotal
        coupon_discount = 0.0
        if coupon == "WELCOME5":
            coupon_discount = 5.00
        elif coupon == "BULK20":
            if subtotal > 200.00:
                coupon_discount = running * 0.20
        running -= coupon_discount

        customer_discount = running * DISCOUNT_RATES[customer_type]
        running -= customer_discount
        if running < 0:
            running = 0.0

        if running > 100.00 or customer_type == "STAFF":
            shipping = 0.0
        else:
            shipping = 7.50

        return Pricing(
            subtotal=round(subtotal, 2),
            customer_discount=round(customer_discount, 2),
            coupon_discount=round(coupon_discount, 2),
            shipping=shipping,
            total=round(running + shipping, 2),
        )

    def calculate_total_with_loyalty(self, lines, customer_type, coupon=None) -> Pricing:
        """Pricing for loyalty-eligible STUDENT orders (R7).

        Applies the student discount, then the loyalty discount, then the
        coupon, then shipping.
        """
        subtotal = 0.0
        for unit_price, quantity in lines:
            subtotal += unit_price * quantity

        running = subtotal
        student_discount = running * DISCOUNT_RATES[customer_type]
        running -= student_discount
        loyalty_discount = LOYALTY.amount(running)
        running -= loyalty_discount
        customer_discount = student_discount + loyalty_discount

        coupon_discount = 0.0
        if coupon == "WELCOME5":
            coupon_discount = 5.00
        elif coupon == "BULK20" and subtotal >= 200.00:
            coupon_discount = running * 0.20
        running -= coupon_discount
        if running < 0:
            running = 0.0

        if running >= 100.00 or customer_type == "STAFF":
            shipping = 0.0
        else:
            shipping = 7.50

        return Pricing(
            subtotal=round(subtotal, 2),
            customer_discount=round(customer_discount, 2),
            coupon_discount=round(coupon_discount, 2),
            shipping=shipping,
            total=round(running + shipping, 2),
        )
