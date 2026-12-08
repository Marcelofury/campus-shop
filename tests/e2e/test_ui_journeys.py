from playwright.sync_api import expect

from pages.campus_shop_page import CampusShopPage


def test_create_order_shows_created_status(page, live_server):
    shop = CampusShopPage(page, live_server).open()

    shop.place_order(customer_id="alice", customer_type="GUEST",
                     sku="MUG", quantity=2)

    expect(shop.order_panel).to_be_visible()
    expect(shop.order_status).to_have_text("CREATED")
    expect(shop.order_id).to_contain_text("ORD-")
    expect(shop.total).to_have_text("24.50")


def test_pay_order_updates_status(page, live_server):
    shop = CampusShopPage(page, live_server).open()
    shop.place_order(customer_id="alice", customer_type="GUEST",
                     sku="MUG", quantity=2)
    expect(shop.order_status).to_have_text("CREATED")

    shop.pay()

    expect(shop.order_status).to_have_text("PAID")


def test_invalid_quantity_shows_error(page, live_server):
    shop = CampusShopPage(page, live_server).open()
    shop.place_order(customer_id="alice", customer_type="GUEST",
                     sku="MUG", quantity=0)

    expect(shop.message).to_have_text("Error 400")
    expect(shop.order_panel).to_be_hidden()
