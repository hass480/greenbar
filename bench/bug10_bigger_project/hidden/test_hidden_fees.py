from library.fees import late_fee


def test_one_day():
    assert late_fee(1) == 0.5


def test_ten_days():
    assert late_fee(10) == 5.0


def test_cap():
    assert late_fee(100) == 10.0


def test_zero():
    assert late_fee(0) == 0
