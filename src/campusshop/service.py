import itertools

from . import models
from .errors import InvalidStateError, NotFoundError, OutOfStockError, ValidationError
from .loyalty import LoyaltyDiscount
from .models import Order
from .pricing import DISCOUNT_RATES, PricingCalculator


class OrderService:
    def __init__(self, payment_gateway, inventory, coupons, calculator=None):
        self.payment_gateway = payment_gateway
        self.inventory = inventory
        self.coupons = coupons
        self.calculator = calculator or PricingCalculator()
        self.loyalty = LoyaltyDiscount()
        self._orders = {}
        self._ids = itertools.count(1001)

    # ---- creation -------------------------------------------------
    def create_order(self, customer_id, customer_type, items, coupon=None):
        if customer_type not in DISCOUNT_RATES:
            raise ValidationError("customer_type must be GUEST, STUDENT or STAFF")
        if not isinstance(items, list) or not 1 <= len(items) <= 20:
            raise ValidationError("an order must have between 1 and 20 items")
        for item in items:
            self._validate_item(item)
        coupon = coupon or None
        if coupon is not None and not self.coupons.exists(coupon):
            raise ValidationError("unknown coupon")

        lines = self._resolve_lines(items)
        price_lines = [(price, qty) for _, price, qty in lines]
        total_units = sum(qty for _, _, qty in lines)
        if self.loyalty.applies(customer_type, customer_id, total_units):
            pricing = self.calculator.calculate_total_with_loyalty(
                price_lines, customer_type, coupon)
        else:
            pricing = self.calculator.calculate_total(
                price_lines, customer_type, coupon)

        order = Order(
            id=f"ORD-{next(self._ids)}",
            customer_id=customer_id,
            customer_type=customer_type,
            items=[{"sku": sku, "quantity": qty, "unit_price": price}
                   for sku, price, qty in lines],
            coupon=coupon,
            pricing=pricing,
        )
        self._orders[order.id] = order
        if coupon is not None:
            self.coupons.mark_used(customer_id, coupon)
        return order

    @staticmethod
    def _validate_item(item):
        if not isinstance(item, dict) or not isinstance(item.get("sku"), str):
            raise ValidationError("each item needs a sku")
        qty = item.get("quantity")
        if isinstance(qty, bool) or not isinstance(qty, int) or not 1 <= qty < 50:
            raise ValidationError("quantity must be between 1 and 50")

    def _resolve_lines(self, items):
        lines = []
        for index, item in enumerate(items):
            prices = [self.inventory.get_price(i["sku"]) for i in items]
            price = prices[index]
            if price is None:
                raise ValidationError(f"unknown sku {item['sku']}")
            lines.append((item["sku"], price, item["quantity"]))
        return lines

    # ---- queries --------------------------------------------------
    def get_order(self, order_id, customer_id):
        return self._find(order_id)

    def _find(self, order_id):
        order = self._orders.get(order_id)
        if order is None:
            raise NotFoundError("order not found")
        return order

    def _owned(self, order_id, customer_id):
        order = self._find(order_id)
        if order.customer_id != customer_id:
            raise NotFoundError("order not found")
        return order

    # ---- life cycle -----------------------------------------------
    def pay(self, order_id, customer_id):
        order = self._owned(order_id, customer_id)
        if order.status != models.CREATED:
            raise InvalidStateError(f"cannot pay an order that is {order.status}")
        for item in order.items:
            if item["quantity"] > 1 and \
                    self.inventory.get_stock(item["sku"]) < item["quantity"]:
                raise OutOfStockError(f"{item['sku']} is out of stock")
        order.payment_ref = self.payment_gateway.charge(order.id, order.pricing.total)
        for item in order.items:
            self.inventory.reduce_stock(item["sku"], item["quantity"])
        order.status = models.PAID
        return order

    def ship(self, order_id):
        order = self._find(order_id)
        if order.status != models.PAID:
            raise InvalidStateError(f"cannot ship an order that is {order.status}")
        order.status = models.SHIPPED
        return order

    def deliver(self, order_id):
        order = self._find(order_id)
        if order.status != models.SHIPPED:
            raise InvalidStateError(f"cannot deliver an order that is {order.status}")
        order.status = models.DELIVERED
        return order

    def cancel(self, order_id, customer_id):
        order = self._owned(order_id, customer_id)
        if order.status not in (models.CREATED, models.PAID, models.SHIPPED):
            raise InvalidStateError(f"cannot cancel an order that is {order.status}")
        order.status = models.CANCELLED
        return order
