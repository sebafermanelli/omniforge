from store.money import format_price


def cart_lines(items):
    return [f"{name}: {format_price(price)}" for name, price in items]
