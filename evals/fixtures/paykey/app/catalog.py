PRICES = {"tea": 450, "cup": 1200}


def price(sku: str) -> int:
    return PRICES[sku]
