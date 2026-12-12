from store.money import format_price


def receipt_email(customer, total, refund=None):
    """Body of the receipt email. `refund` is None when there was no refund."""
    return (
        f"Hi {customer},\n"
        f"Total paid: {format_price(total)}\n"
        f"Refunded: {format_price(refund)}\n"
    )
