"""Collection scope. Directional -- DEL-BOM and BOM-DEL are separate strata."""

# Seed basket from the brief. Replace with a DGCA-passenger-ranked list once
# the traffic data is loaded; keep both directions of every sector.
SEED_ROUTES = [
    ("DEL", "BOM"), ("DEL", "BLR"), ("DEL", "CCU"), ("DEL", "MAA"), ("DEL", "HYD"),
    ("BOM", "BLR"), ("BOM", "CCU"), ("BOM", "HYD"),
    ("BLR", "HYD"), ("BLR", "MAA"), ("CCU", "MAA"),
    ("DEL", "GAU"), ("DEL", "PNQ"), ("BOM", "GOI"), ("DEL", "SXR"),
]

# Day-one subset -- start the collection clock before the full basket is wired.
DAY_ONE_ROUTES = [("DEL", "BOM"), ("DEL", "BLR"), ("BOM", "BLR")]

# Advance-purchase windows, in days. The window is the fixed dimension: it is
# what makes period-to-period comparison valid.
WINDOWS = [1, 7, 15, 30, 45]


def both_directions(routes):
    out = []
    for o, d in routes:
        out += [(o, d), (d, o)]
    return out
