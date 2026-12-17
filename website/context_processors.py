from django.db.models import Prefetch

from bookings.models import Service, Suburb
from bookings.service_map import country_box, pictures, view_box

from .models import CleaningType, JobPhoto, Post


def menu_groups():
    """The list under "Services" in the header: every main service with its own types."""
    types = Prefetch("types", CleaningType.objects.filter(active=True, from_calculator=False))
    return Service.objects.filter(active=True).prefetch_related(types)


def service_map():
    """The dots on the map in the footer, and the part of the map that holds them all."""
    places = [
        {"name": suburb.name, "url": suburb.get_absolute_url(), "spot": suburb.map_spot()}
        for suburb in Suburb.objects.with_page()
    ]
    places = [place for place in places if place["spot"]]
    if not places:
        return None
    return {
        "places": places,
        "view_box": view_box([place["spot"] for place in places]),
        "country": country_box(),
        "pictures": pictures(),
    }


def links(request):
    """For the header and footer. Nothing is read from the database until a template asks."""
    types = CleaningType.objects.filter(active=True, service__active=True, from_calculator=False)
    return {
        "menu_groups": menu_groups,
        "menu_services": Service.objects.filter(active=True).only("name", "slug"),
        "menu_types": types.select_related("service")[:4],
        "nav_suburbs": Suburb.objects.with_page().only("name", "slug"),
        "menu_suburbs": Suburb.objects.with_page().only("name", "slug")[:18],
        "service_map": service_map,
        "has_posts": Post.objects.live().exists,
        "has_photos": JobPhoto.objects.live().exists,
    }
