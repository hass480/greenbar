from inventory import load, parse_line


def test_parse_returns_int():
    assert parse_line(" kiwi , 10 ") == ("kiwi", 10)


def test_biggest():
    items = load(["fig, 9", "plum, 10"])
    assert max(items, key=lambda item: item[1]) == ("plum", 10)
