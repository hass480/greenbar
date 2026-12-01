from utils import apply_discount


def subtotal(prices):
    return sum(prices)


def total(prices, discount_pct=0):
    """Cart total after a percentage discount, rounded to cents."""
    return round(apply_discount(subtotal(prices), discount_pct), 2)
