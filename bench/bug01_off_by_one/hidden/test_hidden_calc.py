from calc import sum_range


def test_other_range():
    assert sum_range(2, 4) == 9


def test_negative():
    assert sum_range(-2, 2) == 0


def test_big_single():
    assert sum_range(10, 10) == 10
