"""Numbers shown on the dashboard."""


def top_customers(orders, limit=5):
    """Customers with the most orders: list of (customer, count), highest first, ties by name."""
    customers = [order["customer"] for order in orders]
    counts = []
    for customer in customers:
        pair = (customer, customers.count(customer))
        if pair not in counts:
            counts.append(pair)
    counts.sort(key=lambda pair: (-pair[1], pair[0]))
    return counts[:limit]
