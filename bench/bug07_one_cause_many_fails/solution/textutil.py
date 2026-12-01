def normalize(s):
    """Lowercase, trim, and collapse runs of whitespace into a single space."""
    return " ".join(s.lower().split())


def words(s):
    text = normalize(s)
    return text.split(" ") if text else []


def word_count(s):
    return len(words(s))


def slugify(s):
    return normalize(s).replace(" ", "-")


def title(s):
    return " ".join(w.capitalize() for w in words(s))


def initials(s):
    return "".join(w[0].upper() for w in words(s))
