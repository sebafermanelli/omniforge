def format_price(amount):
    """Human-readable price. Missing amounts show as a dash."""
    if amount is None:
        return "-"
    return f"${amount:,.2f}"
