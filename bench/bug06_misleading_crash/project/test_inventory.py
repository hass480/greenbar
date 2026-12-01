from inventory import load, names, total_quantity


def test_names():
    assert names(load(["apple, 3", "pear,4"])) == ["apple", "pear"]


def test_total():
    assert total_quantity(load(["apple, 3", "pear,4"])) == 7
