from textutil import normalize, slugify, word_count


def test_tabs_newlines():
    assert normalize("\tX\nY  ") == "x y"


def test_many_spaces():
    assert slugify("  Multiple   Spaces Here ") == "multiple-spaces-here"


def test_empty():
    assert word_count("   ") == 0
