from converter import convert


def test_m_to_mm():
    assert convert(5, "m", "mm") == 5000


def test_same_unit():
    assert convert(3, "m", "m") == 3


def test_mm_to_cm():
    assert convert(30, "mm", "cm") == 3
