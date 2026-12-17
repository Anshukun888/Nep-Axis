"""The map in the footer (templates/partials/service_map.html).

The drawing is the coast of Australia in Web Mercator, so it has the right shape both near and far.
"""

import math

# Change these only together with the drawing.
WEST, NORTH, UNITS = 144.6, -37.66, 580  # The zero point, and the units in one degree of longitude

# Places further away are a typing mistake, or work that is not in Melbourne.
MELBOURNE = {"longitude": (144.2, 145.9), "latitude": (-38.5, -37.2)}

PADDING = 26
SMALLEST = 140  # With one suburb, do not zoom in any closer than this


def mercator(latitude):
    return math.degrees(math.log(math.tan(math.pi / 4 + math.radians(latitude) / 2)))


def spot(latitude, longitude):
    """The place on the drawing, or None when it is unknown or not near Melbourne."""
    if latitude is None or longitude is None:
        return None
    latitude, longitude = float(latitude), float(longitude)
    (west, east), (south, north) = MELBOURNE["longitude"], MELBOURNE["latitude"]
    if not (west <= longitude <= east and south <= latitude <= north):
        return None
    return {
        "x": round((longitude - WEST) * UNITS),
        "y": round((mercator(NORTH) - mercator(latitude)) * UNITS),
    }


def view_box(spots):
    """The part of the drawing that holds every dot, so the map zooms to the suburbs the owner has now."""
    left, right = min(s["x"] for s in spots), max(s["x"] for s in spots)
    top, bottom = min(s["y"] for s in spots), max(s["y"] for s in spots)
    width = max(right - left + 2 * PADDING, SMALLEST)
    height = max(bottom - top + 2 * PADDING, SMALLEST)
    return f"{round((left + right - width) / 2)} {round((top + bottom - height) / 2)} {width} {height}"
