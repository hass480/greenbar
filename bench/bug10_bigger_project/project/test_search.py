from library.books import CATALOG
from library.search import available_titles, by_author


def setup_function():
    for book in CATALOG.values():
        book.available = True


def test_by_author():
    assert by_author("austen") == ["Emma"]


def test_available():
    assert available_titles() == ["Dune", "Emma", "Ubik"]
