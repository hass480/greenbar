from geometry import distance


def test_same_point():
    assert distance((1, 1), (1, 1)) == 0


def test_vertical():
    assert distance((0, 0), (0, 2)) == 2


def test_negative_coords():
    assert distance((-3, 0), (0, 4)) == 5
