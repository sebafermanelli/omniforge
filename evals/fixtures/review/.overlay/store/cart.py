from store.money import format_price


def cart_lines(items, currency="USD"):
    return [f"{name}: {format_price(price, currency)}" for name, price in items]
