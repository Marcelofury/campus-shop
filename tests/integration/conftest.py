import pytest

from campusshop.app import create_app
from campusshop.coupons import CouponRepository
from campusshop.gateways import InMemoryInventory, PaymentGateway
from campusshop.service import OrderService


class ControllablePaymentGateway(PaymentGateway):
    def __init__(self):
        self.charges = []
        self.refunds = []
        self.fail_with = None

    def charge(self, order_id, amount):
        if self.fail_with is not None:
            raise self.fail_with
        ref = f"pay_{order_id}"
        self.charges.append((ref, amount))
        return ref

    def refund(self, payment_ref, amount):
        self.refunds.append((payment_ref, amount))


@pytest.fixture
def gateway():
    return ControllablePaymentGateway()


@pytest.fixture
def service(gateway):
    return OrderService(gateway, InMemoryInventory(), CouponRepository())


@pytest.fixture
def client(service):
    return create_app(service).test_client()


@pytest.fixture
def alice():
    return {"X-Customer-Id": "alice"}


@pytest.fixture
def bob():
    return {"X-Customer-Id": "bob"}
