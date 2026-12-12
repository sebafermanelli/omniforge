"""How values are written for people (see docs/CONVENTIONS.md)."""


def fmt_date(iso):
    """'2025-03-07' -> '07.03.2025'"""
    year, month, day = iso.split("-")
    return "%s.%s.%s" % (day, month, year)


def fmt_kg(value):
    """12.5 -> '12,5'"""
    return ("%.1f" % value).replace(".", ",")


def fmt_money(value):
    """4.5 -> '4,50'"""
    return ("%.2f" % value).replace(".", ",")
