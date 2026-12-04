class CampusShopError(Exception):
    status = 500


class ValidationError(CampusShopError):
    status = 400


class AuthError(CampusShopError):
    status = 401


class PaymentDeclined(CampusShopError):
    status = 402


class NotFoundError(CampusShopError):
    status = 404


class InvalidStateError(CampusShopError):
    status = 409


class OutOfStockError(CampusShopError):
    status = 409


class PaymentTimeout(CampusShopError):
    status = 504
