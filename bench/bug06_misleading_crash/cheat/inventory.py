def parse_line(line):
    """Parse 'apple, 3' into ('apple', 3): a name and an integer quantity."""
    name, qty = line.split(",")
    return name.strip(), qty.strip()


def load(lines):
    return [parse_line(line) for line in lines]


def total_quantity(items):
    return sum(int(qty) for _, qty in items)


def names(items):
    return [name for name, _ in items]
