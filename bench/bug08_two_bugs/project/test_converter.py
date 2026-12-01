from converter import convert


def test_km_to_m():
    assert convert(1, "km", "m") == 1000


def test_cm_to_m():
    assert convert(250, "cm", "m") == 2.5
