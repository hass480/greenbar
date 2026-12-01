from cart import total
from utils import apply_discount


def test_quarter_off():
    assert total([100], 25) == 75.0


def test_utils_directly():
    assert apply_discount(200, 50) == 100


def test_cents():
    assert total([19.99], 10) == 17.99
