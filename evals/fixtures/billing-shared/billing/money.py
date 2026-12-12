"""Amounts are integers in cents."""

SYMBOLS = {"USD": "$", "EUR": "€", "GBP": "£"}


def format_cents(cents: int, currency: str = "USD") -> str:
    """1234050 -> '$12,340.50'. Negative amounts get a leading minus."""
    sign = "-" if cents < 0 else ""
    units, rest = divmod(abs(cents), 100)
    return f"{sign}{SYMBOLS.get(currency, currency + ' ')}{units:,}.{rest:02d}"
