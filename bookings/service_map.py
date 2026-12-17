"""The map in the footer (templates/partials/service_map.html).

Pictures of a real map (static/img/map/) with a dot on each suburb. They are on our own server, so visitors' details
go to nobody. They were made from OpenStreetMap data with the "bright" style of OpenFreeMap, in Web Mercator.
The licence asks us to name the makers, so keep the small "i" button on the map.
"""

import math

WEST, NORTH, UNITS = 150.6, -33.6, 580  # The zero point, and the units in one degree of longitude
# The Sydney picture has no place names of its own: service-map.js writes a name next to every dot.
# The edges of each picture: west, south, east and north. Change these only together with the pictures.
# The zoom goes through them from the first to the last.
PICTURES = {
    "australia": (97, -48.6024, 170, -2.4964),
    "south-east": (138.215, -39.74, 158.375, -25.1781),
    "new-south-wales": (147.967, -35.3368, 152.863, -31.829),
    "sydney": (150.4, -34.3, 151.7, -33.4),
}
COUNTRY = (111, -45, 156, -8.5)  # What the zoom starts with

# Places further away are a typing mistake, or work that is not in Sydney.
SYDNEY = {"longitude": (150.4, 151.5), "latitude": (-34.3, -33.4)}

PADDING = 26
SMALLEST = 140  # With one suburb, do not zoom in any closer than this


def mercator(latitude):
    return math.degrees(math.log(math.tan(math.pi / 4 + math.radians(latitude) / 2)))


def box(west, south, east, north):
    """Left, top, width and height."""
    top, bottom = ((mercator(NORTH) - mercator(latitude)) * UNITS for latitude in [north, south])
    return [round(number, 1) for number in [(west - WEST) * UNITS, top, (east - west) * UNITS, bottom - top]]


def pictures():
    names = ["x", "y", "width", "height"]
    return [dict(zip(names, box(*edges)), file=f"img/map/{name}.webp") for name, edges in PICTURES.items()]


def country_box():
    return " ".join(str(number) for number in box(*COUNTRY))


def spot(latitude, longitude):
    """The place on the map, or None when it is unknown or not near Sydney."""
    if latitude is None or longitude is None:
        return None
    latitude, longitude = float(latitude), float(longitude)
    (west, east), (south, north) = SYDNEY["longitude"], SYDNEY["latitude"]
    if not (west <= longitude <= east and south <= latitude <= north):
        return None
    return {
        "x": round((longitude - WEST) * UNITS),
        "y": round((mercator(NORTH) - mercator(latitude)) * UNITS),
    }


def view_box(spots):
    """The part of the map that holds every dot, so the map zooms to the suburbs the owner has now."""
    left, right = min(s["x"] for s in spots), max(s["x"] for s in spots)
    top, bottom = min(s["y"] for s in spots), max(s["y"] for s in spots)
    width = max(right - left + 2 * PADDING, SMALLEST)
    height = max(bottom - top + 2 * PADDING, SMALLEST)
    return f"{round((left + right - width) / 2)} {round((top + bottom - height) / 2)} {width} {height}"
