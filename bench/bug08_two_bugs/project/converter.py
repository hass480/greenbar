from units import FACTORS


def convert(value, src, dst):
    """Convert value from unit src to unit dst, e.g. convert(1, 'km', 'm') == 1000."""
    return value * FACTORS[dst] / FACTORS[src]
