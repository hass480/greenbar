from datetime import date

from library.books import CATALOG
from library.loans import borrow, return_book
from library.members import Member


def setup_function():
    for book in CATALOG.values():
        book.available = True


def test_on_time_return_is_free():
    m = Member(1, "Ana")
    loan = borrow(m, "111", date(2026, 1, 1))
    assert return_book(m, loan, date(2026, 1, 10)) == 0


def test_three_days_late():
    m = Member(2, "Ben")
    loan = borrow(m, "222", date(2026, 1, 1))
    assert return_book(m, loan, date(2026, 1, 18)) == 1.5


def test_cannot_borrow_taken_book():
    a, b = Member(3, "Cy"), Member(4, "Di")
    borrow(a, "333", date(2026, 1, 1))
    assert borrow(b, "333", date(2026, 1, 2)) is None
