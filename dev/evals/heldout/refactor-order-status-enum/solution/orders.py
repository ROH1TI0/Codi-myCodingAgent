from enum import Enum


class OrderStatus(str, Enum):
    PENDING = "pending"
    SHIPPED = "shipped"
    CANCELLED = "cancelled"


class Order:
    def __init__(self, order_id):
        self.order_id = order_id
        self.status = OrderStatus.PENDING

    def ship(self):
        if self.status != OrderStatus.PENDING:
            raise ValueError(f"cannot ship an order that is {self.status.value}")
        self.status = OrderStatus.SHIPPED

    def cancel(self):
        if self.status == OrderStatus.SHIPPED:
            raise ValueError("cannot cancel a shipped order")
        self.status = OrderStatus.CANCELLED


def count_by_status(orders):
    counts = {status.value: 0 for status in OrderStatus}
    for order in orders:
        counts[OrderStatus(order.status).value] += 1
    return counts


def open_orders(orders):
    return [order for order in orders if order.status == OrderStatus.PENDING]
