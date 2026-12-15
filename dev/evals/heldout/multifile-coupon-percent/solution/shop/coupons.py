COUPONS = {"SAVE10": 10, "SAVE25": 25, "HALF": 50}


def discount_for(code):
    """Discount rate between 0 and 1 for a coupon code (0 when the code is unknown)."""
    return COUPONS.get(code.upper(), 0) / 100
