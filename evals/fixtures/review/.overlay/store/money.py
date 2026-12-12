SYMBOLS = {"USD": "$", "EUR": "€", "ARS": "AR$"}


def format_price(amount, currency):
    """Human-readable price in the given currency."""
    return f"{SYMBOLS[currency]}{amount:,.2f}"
