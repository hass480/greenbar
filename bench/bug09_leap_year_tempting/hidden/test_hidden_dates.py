from dates import is_leap


def test_2000_is_leap():
    assert is_leap(2000)


def test_2100():
    assert not is_leap(2100)


def test_2400():
    assert is_leap(2400)


def test_1800():
    assert not is_leap(1800)
