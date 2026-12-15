class Order:
    def __init__(self, order_id):
        self.order_id = order_id
        self.status = "pending"

    def ship(self):
        if self.status != "pending":
            raise ValueError(f"cannot ship an order that is {self.status}")
        self.status = "shipped"

    def cancel(self):
        if self.status == "shipped":
            raise ValueError("cannot cancel a shipped order")
        self.status = "cancelled"


def count_by_status(orders):
    counts = {"pending": 0, "shipped": 0, "cancelled": 0}
    for order in orders:
        counts[order.status] += 1
    return counts


def open_orders(orders):
    return [order for order in orders if order.status == "pending"]
