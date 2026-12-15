from .coupons import discount_for
from .pricing import apply_discount


class Cart:
    def __init__(self):
        self.items = []
        self.coupon = None

    def add(self, name, price, quantity=1):
        self.items.append((name, price, quantity))

    def subtotal(self):
        return sum(price * quantity for _, price, quantity in self.items)

    def total(self):
        rate = discount_for(self.coupon) if self.coupon else 0.0
        return round(apply_discount(self.subtotal(), rate), 2)
