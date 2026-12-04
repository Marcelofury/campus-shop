import os

from flask import Flask, jsonify, request, send_from_directory

from .coupons import CouponRepository
from .errors import AuthError, CampusShopError, ValidationError
from .gateways import InMemoryInventory, SimulatedPaymentGateway
from .service import OrderService

UI_DIR = os.path.join(os.path.dirname(__file__), "..", "..", "ui")


def build_default_service():
    return OrderService(SimulatedPaymentGateway(), InMemoryInventory(),
                        CouponRepository())


def create_app(service=None):
    app = Flask(__name__)
    svc = service or build_default_service()

    def customer_id():
        value = request.headers.get("X-Customer-Id", "").strip()
        if not value:
            raise AuthError("X-Customer-Id header is required")
        return value

    @app.errorhandler(CampusShopError)
    def handle_known(err):
        return jsonify(error=str(err)), err.status

    @app.errorhandler(Exception)
    def handle_unknown(err):
        code = getattr(err, "code", None)
        if isinstance(code, int):  # werkzeug HTTP errors (404, 405, ...)
            return jsonify(error=getattr(err, "description", "error")), code
        return jsonify(error="internal error"), 500

    @app.get("/health")
    def health():
        return jsonify(status="ok")

    @app.get("/products")
    def products():
        return jsonify(svc.inventory.list_products())

    @app.post("/orders")
    def create_order():
        cid = customer_id()
        body = request.get_json(silent=True)
        if not isinstance(body, dict):
            raise ValidationError("request body must be a JSON object")
        order = svc.create_order(cid, body.get("customer_type"),
                                 body.get("items"), body.get("coupon"))
        return jsonify(order.to_dict()), 201

    @app.get("/orders/<order_id>")
    def get_order(order_id):
        return jsonify(svc.get_order(order_id, customer_id()).to_dict())

    @app.post("/orders/<order_id>/pay")
    def pay(order_id):
        return jsonify(svc.pay(order_id, customer_id()).to_dict())

    @app.post("/orders/<order_id>/cancel")
    def cancel(order_id):
        return jsonify(svc.cancel(order_id, customer_id()).to_dict())

    @app.post("/orders/<order_id>/ship")
    def ship(order_id):
        return jsonify(svc.ship(order_id).to_dict())

    @app.post("/orders/<order_id>/deliver")
    def deliver(order_id):
        return jsonify(svc.deliver(order_id).to_dict())

    @app.get("/ui")
    def ui():
        return send_from_directory(os.path.abspath(UI_DIR), "index.html")

    return app
