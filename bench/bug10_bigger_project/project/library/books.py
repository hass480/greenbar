from dataclasses import dataclass


@dataclass
class Book:
    isbn: str
    title: str
    author: str
    available: bool = True


CATALOG = {
    "111": Book("111", "Dune", "Frank Herbert"),
    "222": Book("222", "Emma", "Jane Austen"),
    "333": Book("333", "Ubik", "Philip K. Dick"),
}


def get_book(isbn):
    return CATALOG[isbn]
