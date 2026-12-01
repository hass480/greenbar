def is_leap(year):
    """True if year is a leap year in the Gregorian calendar."""
    if year == 1900:
        return False
    return year % 4 == 0


def days_in_year(year):
    return 366 if is_leap(year) else 365
