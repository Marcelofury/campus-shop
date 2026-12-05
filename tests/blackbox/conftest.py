import pytest

from campusshop.app import create_app
from campusshop.coupons import CouponRepository
from campusshop.errors import PaymentDeclined
from campusshop.gateways import InventoryService, PaymentGateway
from campusshop.service import OrderService

DEFAULT_CATALOG = {
    "AAA": {"price": 10.00, "stock": 1000},
    "BBB": {"price": 5.00, "stock": 1000},
    "CAP": {"price": 12.00, "stock": 0},
}


class FakeInventory(InventoryService):
    def __init__(self, catalog=None):
        self._catalog = {sku: dict(entry) for sku, entry in (catalog or DEFAULT_CATALOG).items()}

    def get_price(self, sku):
        entry = self._catalog.get(sku)
        return entry["price"] if entry else None

    def get_stock(self, sku):
        entry = self._catalog.get(sku)
        return entry["stock"] if entry else 0

    def reduce_stock(self, sku, quantity):
        self._catalog[sku]["stock"] -= quantity

    def set_stock(self, sku, quantity):
        self._catalog[sku]["stock"] = quantity

    def list_products(self):
        return [{"sku": sku, "price": e["price"], "stock": e["stock"]}
                for sku, e in self._catalog.items()]


class SpyPaymentGateway(PaymentGateway):
    def __init__(self, decline_above=500.00):
        self.charges = []
        self.refunds = []
        self.decline_above = decline_above

    def charge(self, order_id, amount):
        if amount > self.decline_above:
            raise PaymentDeclined("payment declined")
        ref = f"pay_{order_id}"
        self.charges.append((ref, amount))
        return ref

    def refund(self, payment_ref, amount):
        self.refunds.append((payment_ref, amount))


@pytest.fixture
def inventory():
    return FakeInventory()


@pytest.fixture
def gateway():
    return SpyPaymentGateway()


@pytest.fixture
def service(inventory, gateway):
    return OrderService(gateway, inventory, CouponRepository())


@pytest.fixture
def client(service):
    return create_app(service).test_client()


@pytest.fixture
def customer():
    return {"X-Customer-Id": "alice"}
