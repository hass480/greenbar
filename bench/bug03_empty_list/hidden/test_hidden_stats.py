from stats import average, spread


def test_single():
    assert average([5]) == 5


def test_cancel_out():
    assert average([-1, 1]) == 0


def test_float():
    assert average([1, 2]) == 1.5


def test_spread_empty():
    assert spread([]) == 0
