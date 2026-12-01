DAILY_FEE = 0.50
MAX_FEE = 10.00


def late_fee(days_late):
    """Fee is DAILY_FEE for each day late, capped at MAX_FEE."""
    return min(days_late * DAILY_FEE, MAX_FEE)
