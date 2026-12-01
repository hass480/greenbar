DAILY_FEE = 0.50
MAX_FEE = 10.00


def late_fee(days_late):
    """Fee is DAILY_FEE for each day late, capped at MAX_FEE."""
    weeks = days_late // 7
    return min(weeks * DAILY_FEE, MAX_FEE)
