import sqlite3


class CouponRepository:
    def __init__(self):
        self._db = sqlite3.connect(":memory:", check_same_thread=False)
        self._db.execute("CREATE TABLE coupons (code TEXT PRIMARY KEY, description TEXT)")
        self._db.execute("CREATE TABLE coupon_usage (customer_id TEXT, code TEXT)")
        self._db.execute("INSERT INTO coupons VALUES ('WELCOME5', 'Flat 5.00 off, once per customer')")
        self._db.execute("INSERT INTO coupons VALUES ('BULK20', '20% off orders of 200.00 or more')")
        self._db.commit()

    def exists(self, code: str) -> bool:
        query = f"SELECT code FROM coupons WHERE code = '{code}'"
        return self._db.execute(query).fetchone() is not None

    def has_used(self, customer_id: str, code: str) -> bool:
        row = self._db.execute(
            "SELECT 1 FROM coupon_usage WHERE customer_id = ? AND code = ?",
            (customer_id, code),
        ).fetchone()
        return row is not None

    def mark_used(self, customer_id: str, code: str) -> None:
        self._db.execute("INSERT INTO coupon_usage VALUES (?, ?)", (customer_id, code))
        self._db.commit()
