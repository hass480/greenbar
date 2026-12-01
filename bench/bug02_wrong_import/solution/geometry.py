from math import sqrt


def distance(p, q):
    """Straight-line distance between points p and q, each an (x, y) tuple."""
    return sqrt((p[0] - q[0]) ** 2 + (p[1] - q[1]) ** 2)
