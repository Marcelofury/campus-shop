LOYALTY_RATE = 0.02
STUDENT_ID_SUFFIX = "@stud.campus.edu"
LOYALTY_MIN_ITEMS = 5


class LoyaltyDiscount:
    """Eligibility rule and amount for the R7 student loyalty discount."""

    rate = LOYALTY_RATE
    suffix = STUDENT_ID_SUFFIX
    min_items = LOYALTY_MIN_ITEMS

    def applies(self, customer_type, customer_id, item_count):
        return (
            customer_type == "STUDENT"
            and isinstance(customer_id, str)
            and customer_id.endswith(self.suffix)
            and item_count >= self.min_items
        )

    def amount(self, after_student_total):
        return after_student_total * self.rate
