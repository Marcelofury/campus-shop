from dataclasses import asdict, dataclass

from .pricing import Pricing

CREATED, PAID, SHIPPED, DELIVERED, CANCELLED = (
    "CREATED", "PAID", "SHIPPED", "DELIVERED", "CANCELLED")


@dataclass
class Order:
    id: str
    customer_id: str
    customer_type: str
    items: list
    coupon: str
    pricing: Pricing
    status: str = CREATED
    payment_ref: str = None

    def to_dict(self):
        return asdict(self)
