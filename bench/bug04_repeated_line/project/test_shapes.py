from shapes import area_rectangle, area_parallelogram, area_triangle, area_circle


def test_rectangle():
    assert area_rectangle(4, 3) == 12


def test_parallelogram():
    assert area_parallelogram(4, 3) == 12


def test_triangle():
    assert area_triangle(4, 3) == 6


def test_circle():
    assert area_circle(1) == 3.14
