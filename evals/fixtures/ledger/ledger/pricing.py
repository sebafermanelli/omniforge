"""Order amounts."""

_cache = {}


def net_amount(order):
    """Amount after the order's discount. Cached, because it is called many times per batch."""
    key = order["id"]
    if key not in _cache:
        _cache[key] = order["amount"] * (1 - order.get("discount", 0))
    return _cache[key]
