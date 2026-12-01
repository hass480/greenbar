from shapes import area_parallelogram, area_triangle


def test_triangle_other():
    assert area_triangle(5, 2) == 5


def test_triangle_half():
    assert area_triangle(3, 3) == 4.5


def test_parallelogram_still_ok():
    assert area_parallelogram(5, 2) == 10
