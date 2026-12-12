"""Late fees."""


def late_fee_cents(days_late, daily_cents, cap_cents=None, tier="standard", grace=1):
    f = 0
    d = days_late
    if d is None:
        d = 0
    t = tier
    if t == "supporter":
        g = grace + 2
    else:
        g = grace
    if d > g:
        if d > 30:
            d = 30
        r = daily_cents
        if r is None:
            r = 50
        f = d * r
        if cap_cents is not None:
            if f > cap_cents:
                f = cap_cents
        if t == "concession":
            f = int(f / 2)
    else:
        f = 0
    return f


def format_cents(cents):
    """1250 -> '$12.50'."""
    return "$%d.%02d" % (cents // 100, cents % 100)
