from calendar_rules import days_in_february, is_leap


def test_leap_rules():
    assert not is_leap(2023)
    assert is_leap(2024)
    assert not is_leap(1900)
    assert is_leap(2000)


def test_february():
    assert days_in_february(2024) == 29
    assert days_in_february(2100) == 28
