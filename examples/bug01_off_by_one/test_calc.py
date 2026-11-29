from calc import sum_range


def test_sum_range():
    assert sum_range(1, 5) == 15


def test_single_number():
    assert sum_range(3, 3) == 3


def test_zero_start():
    assert sum_range(0, 2) == 3
