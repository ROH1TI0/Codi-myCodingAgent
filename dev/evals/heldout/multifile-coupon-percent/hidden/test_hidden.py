from shop.cart import Cart
from shop.pricing import apply_discount


def cart(coupon=None):
    c = Cart()
    c.add("book", 20.0)
    c.add("pen", 15.0, 2)
    c.coupon = coupon
    return c


def test_coupons_apply_percent_off():
    assert cart().total() == 50.0
    assert cart("SAVE10").total() == 45.0
    assert cart("save25").total() == 37.5
    assert cart("HALF").total() == 25.0
    assert cart("BOGUS").total() == 50.0


def test_pricing_contract_unchanged():
    assert apply_discount(80.0, 0.25) == 60.0
