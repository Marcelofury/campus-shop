"""External collaborators, defined as interfaces so they can be injected."""
import time
from abc import ABC, abstractmethod

from .errors import PaymentDeclined


class PaymentGateway(ABC):
    @abstractmethod
    def charge(self, order_id: str, amount: float) -> str:
        """Charge the customer and return a payment reference."""

    @abstractmethod
    def refund(self, payment_ref: str, amount: float) -> None:
        """Refund a previous charge."""


class InventoryService(ABC):
    @abstractmethod
    def get_price(self, sku: str):
        """Return the unit price, or None if the SKU is unknown."""

    @abstractmethod
    def get_stock(self, sku: str) -> int:
        """Return units currently in stock."""

    @abstractmethod
    def reduce_stock(self, sku: str, quantity: int) -> None:
        """Remove units from stock."""

    def list_products(self) -> list:
        return []


class SimulatedPaymentGateway(PaymentGateway):
    """Accepts every charge up to 500.00 and declines anything above."""

    def __init__(self):
        self.charges = []
        self.refunds = []

    def charge(self, order_id, amount):
        if amount > 500.00:
            raise PaymentDeclined("payment declined")
        ref = f"pay_{order_id}"
        self.charges.append((ref, amount))
        return ref

    def refund(self, payment_ref, amount):
        self.refunds.append((payment_ref, amount))


class InMemoryInventory(InventoryService):
    def __init__(self):
        self._catalog = {
            "NOTEBOOK": {"price": 4.00, "stock": 500},
            "MUG": {"price": 8.50, "stock": 200},
            "CAP": {"price": 12.00, "stock": 0},
            "TSHIRT": {"price": 15.00, "stock": 100},
            "HOODIE": {"price": 45.00, "stock": 30},
        }

    def get_price(self, sku):
        time.sleep(0.001)  # simulated network latency
        entry = self._catalog.get(sku)
        return entry["price"] if entry else None

    def get_stock(self, sku):
        entry = self._catalog.get(sku)
        return entry["stock"] if entry else 0

    def reduce_stock(self, sku, quantity):
        self._catalog[sku]["stock"] -= quantity

    def list_products(self):
        return [{"sku": s, "price": e["price"], "stock": e["stock"]}
                for s, e in self._catalog.items()]
