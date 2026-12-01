def apply_discount(price, pct):
    """Return price reduced by pct percent, e.g. apply_discount(200, 10) == 180."""
    return price * (1 - pct / 100)
