from dataclasses import dataclass
from datetime import date

from library.books import get_book
from library.dates_util import days_late, due_date
from library.fees import late_fee
from library.members import can_borrow


@dataclass
class Loan:
    isbn: str
    borrowed_on: date


def borrow(member, isbn, today):
    book = get_book(isbn)
    if not book.available or not can_borrow(member):
        return None
    book.available = False
    loan = Loan(isbn, today)
    member.loans.append(loan)
    return loan


def return_book(member, loan, today):
    """Return the book and the late fee owed."""
    get_book(loan.isbn).available = True
    member.loans.remove(loan)
    return late_fee(days_late(due_date(loan.borrowed_on), today))
