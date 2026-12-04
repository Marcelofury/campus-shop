import pytest

from campusshop.app import create_app


@pytest.fixture
def client():
    return create_app().test_client()


@pytest.fixture
def alice():
    return {"X-Customer-Id": "alice"}
