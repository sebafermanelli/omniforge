from dataclasses import dataclass


@dataclass
class Order:
    id: int
    customer_name: str
    customer_email: str
    total: float


def from_row(row):
    return Order(row["id"], row["customer_name"], row["customer_email"], row["total"])
