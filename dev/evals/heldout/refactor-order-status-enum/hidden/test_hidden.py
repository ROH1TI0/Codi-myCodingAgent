import ast
import pathlib

import orders
import pytest
from orders import Order, OrderStatus, count_by_status, open_orders


def test_enum_shape():
    assert issubclass(OrderStatus, str)
    assert [s.value for s in OrderStatus] == ["pending", "shipped", "cancelled"]
    assert OrderStatus.SHIPPED == "shipped"


def test_behavior_unchanged():
    a, b, c = Order(1), Order(2), Order(3)
    b.ship()
    c.cancel()
    assert a.status == "pending" and b.status == "shipped" and c.status == "cancelled"
    assert count_by_status([a, b, c, Order(4)]) == {"pending": 2, "shipped": 1, "cancelled": 1}
    assert open_orders([a, b, c]) == [a]
    with pytest.raises(ValueError):
        b.cancel()
    with pytest.raises(ValueError):
        c.ship()


def test_no_status_literals_outside_the_enum():
    tree = ast.parse(pathlib.Path(orders.__file__).read_text())
    enum = next(n for n in tree.body if isinstance(n, ast.ClassDef) and n.name == "OrderStatus")
    inside = {id(n) for n in ast.walk(enum)}
    literals = [
        n.value for n in ast.walk(tree)
        if isinstance(n, ast.Constant) and n.value in {"pending", "shipped", "cancelled"} and id(n) not in inside
    ]
    assert literals == []
