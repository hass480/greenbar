from library.books import CATALOG


def by_author(name):
    return sorted(b.title for b in CATALOG.values() if name.lower() in b.author.lower())


def available_titles():
    return sorted(b.title for b in CATALOG.values() if b.available)
