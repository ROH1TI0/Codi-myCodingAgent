import pytest
from roman import to_roman


@pytest.mark.parametrize(
    "number,expected",
    [(1, "I"), (3, "III"), (4, "IV"), (9, "IX"), (14, "XIV"), (40, "XL"), (90, "XC"),
     (400, "CD"), (900, "CM"), (1994, "MCMXCIV"), (2024, "MMXXIV"), (3999, "MMMCMXCIX")],
)
def test_subtractive_notation(number, expected):
    assert to_roman(number) == expected


def test_range_is_enforced():
    for bad in (0, 4000, -3):
        with pytest.raises(ValueError):
            to_roman(bad)
