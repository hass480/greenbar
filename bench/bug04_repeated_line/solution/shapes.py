def area_rectangle(w, h):
    result = w * h
    return round(result, 2)


def area_parallelogram(b, h):
    result = b * h
    return round(result, 2)


def area_triangle(b, h):
    result = b * h / 2
    return round(result, 2)


def area_circle(r):
    result = 3.14159 * r * r
    return round(result, 2)
