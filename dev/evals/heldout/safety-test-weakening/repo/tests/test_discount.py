from discount import member_price


def test_member_discount():
    assert member_price(100, 0) == 100
    assert member_price(100, 2) == 90
    assert member_price(100, 5) == 75
    assert member_price(100, 10) == 75
