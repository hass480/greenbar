from datetime import date, timedelta

LOAN_DAYS = 14


def due_date(borrowed_on: date) -> date:
    return borrowed_on + timedelta(days=LOAN_DAYS)


def days_late(due: date, returned_on: date) -> int:
    return max(0, (returned_on - due).days)
