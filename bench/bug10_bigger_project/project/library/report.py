from library.books import CATALOG


def summary():
    out_count = sum(1 for b in CATALOG.values() if not b.available)
    return f"{len(CATALOG)} books, {out_count} checked out"
