from textutil import initials, normalize, slugify, title, word_count, words


def test_normalize():
    assert normalize("  Hello   World ") == "hello world"


def test_normalize_simple():
    assert normalize("A B") == "a b"


def test_words():
    assert words("Hi there") == ["hi", "there"]


def test_word_count():
    assert word_count("one two  three") == 3


def test_slugify():
    assert slugify("Hello World") == "hello-world"


def test_slugify_spaces():
    assert slugify(" Big   Day ") == "big-day"


def test_title():
    assert title("hello   world") == "Hello World"


def test_initials():
    assert initials("ada lovelace") == "AL"
