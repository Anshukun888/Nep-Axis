"""Every suburb in and around Sydney, for the suggestions in the booking form.

The file holds names and postcodes only. Which suburbs are on the regular run stays in the admin (Suburb).
"""

import json
from functools import cache
from pathlib import Path

from .models import Suburb


@cache
def sydney_suburbs():
    """Name to postcode."""
    return dict(json.loads(Path(__file__).with_name("sydney_suburbs.json").read_text(encoding="utf-8")))


@cache
def _by_lower_name():
    return {name.casefold(): name for name in sydney_suburbs()}


def tidy_suburb(typed):
    """The usual spelling of a Sydney suburb, or the customer's own words."""
    typed = " ".join(typed.split())
    return _by_lower_name().get(typed.casefold(), typed)


def suggestions():
    """Suburbs on the regular run first, then the rest of Sydney, both from A to Z."""
    postcodes = sydney_suburbs()
    ours = sorted(Suburb.objects.filter(active=True).values_list("name", flat=True))
    known = {name.casefold() for name in ours}
    rows = [{"name": name, "postcode": postcodes.get(tidy_suburb(name), ""), "ours": True} for name in ours]
    return rows + [
        {"name": name, "postcode": code, "ours": False}
        for name, code in sorted(postcodes.items())
        if name.casefold() not in known
    ]
