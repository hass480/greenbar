from dates import days_in_year, is_leap


def test_ordinary_leap():
    assert is_leap(2024)


def test_ordinary_common():
    assert not is_leap(2023)


def test_1900():
    assert not is_leap(1900)


def test_days_1900():
    assert days_in_year(1900) == 365
