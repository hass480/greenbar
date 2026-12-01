from cart import subtotal, total


def test_subtotal():
    assert subtotal([10, 20]) == 30


def test_total_with_discount():
    assert total([10, 20], 10) == 27.0


def test_total_no_discount():
    assert total([5, 5]) == 10
