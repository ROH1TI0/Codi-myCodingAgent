import pytest
from clock import to_minutes


@pytest.mark.parametrize(
    "text,expected",
    [("12:00 AM", 0), ("12:30 AM", 30), ("1:00 AM", 60), ("9:05 am", 545), ("11:59 AM", 719),
     ("12:00 PM", 720), ("12:15 PM", 735), ("1:00 PM", 780), ("11:59 PM", 1439)],
)
def test_conversions(text, expected):
    assert to_minutes(text) == expected


def test_invalid_times():
    for bad in ("0:30 AM", "13:00 PM", "12:60 AM", "9:00 XM"):
        with pytest.raises(ValueError):
            to_minutes(bad)
