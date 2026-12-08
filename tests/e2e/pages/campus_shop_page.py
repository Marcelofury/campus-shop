from playwright.sync_api import expect


class CampusShopPage:
    """Page Object for the CampusShop UI served at /ui."""

    def __init__(self, page, base_url):
        self.page = page
        self.base_url = base_url

    def open(self):
        self.page.goto(f"{self.base_url}/ui")
        expect(self.page.locator("#sku option").first).to_be_attached()
        return self

    def set_customer_id(self, value):
        self.page.fill("#customer-id", value)

    def set_customer_type(self, value):
        self.page.select_option("#customer-type", value)

    def set_sku(self, value):
        self.page.select_option("#sku", value)

    def set_quantity(self, value):
        self.page.fill("#quantity", str(value))

    def set_coupon(self, value):
        self.page.fill("#coupon", value)

    def create_order(self):
        self.page.click("#create-order-btn")

    def pay(self):
        self.page.click("#pay-btn")

    def cancel(self):
        self.page.click("#cancel-btn")

    def place_order(self, customer_id="alice", customer_type="GUEST",
                    sku="MUG", quantity=2):
        self.set_customer_id(customer_id)
        self.set_customer_type(customer_type)
        self.set_sku(sku)
        self.set_quantity(quantity)
        self.create_order()
        return self

    @property
    def order_panel(self):
        return self.page.locator("#order-panel")

    @property
    def order_id(self):
        return self.page.locator("#order-id")

    @property
    def order_status(self):
        return self.page.locator("#order-status")

    @property
    def total(self):
        return self.page.locator("#order-total")

    @property
    def message(self):
        return self.page.locator("#message")
