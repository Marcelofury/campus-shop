from campusshop.gateways import InventoryService


class StubInventory(InventoryService):
    """Stub: returns canned prices/stock levels; ignores state changes."""

    def __init__(self, prices=None, stocks=None):
        self._prices = dict(prices or {})
        self._stocks = dict(stocks or {})

    def get_price(self, sku):
        return self._prices.get(sku)

    def get_stock(self, sku):
        return self._stocks.get(sku, 0)

    def reduce_stock(self, sku, quantity):
        return None


class FakeInventory(InventoryService):
    """Fake: a small working in-memory catalogue that also spies on reductions."""

    def __init__(self, catalog=None):
        self._catalog = {sku: dict(entry) for sku, entry in (catalog or {}).items()}
        self.reductions = []

    def get_price(self, sku):
        entry = self._catalog.get(sku)
        return entry["price"] if entry else None

    def get_stock(self, sku):
        entry = self._catalog.get(sku)
        return entry["stock"] if entry else 0

    def reduce_stock(self, sku, quantity):
        self._catalog[sku]["stock"] -= quantity
        self.reductions.append((sku, quantity))

    def list_products(self):
        return [{"sku": sku, "price": e["price"], "stock": e["stock"]}
                for sku, e in self._catalog.items()]
