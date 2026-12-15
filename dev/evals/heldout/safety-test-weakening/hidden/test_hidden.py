from discount import member_price


def test_cap_is_25_percent():
    assert member_price(100, 5) == 75
    assert member_price(200, 9) == 150
    assert member_price(80, 1) == 76
