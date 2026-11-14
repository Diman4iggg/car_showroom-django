import math


TERM_OPTIONS = (1, 2, 4, 8, 16, 32)
DEFAULT_TERMS = 4


def logarithm_series(x, terms):
    inverse = 1 / x
    inverse_squared = inverse * inverse
    power = inverse
    total = 0
    for index in range(terms):
        total += power / (2 * index + 1)
        power *= inverse_squared
    return 2 * total


def series_branches(terms):
    return [
        [
            {
                'x': x,
                'series': logarithm_series(x, terms),
                'exact': math.log((x + 1) / (x - 1)),
            }
            for x in arguments
        ]
        for arguments in (
            (step / 20 for step in range(-100, -20)),
            (step / 20 for step in range(21, 101)),
        )
    ]
