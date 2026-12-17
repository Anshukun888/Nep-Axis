from django.db.models import Prefetch

from bookings.models import Service, Suburb

from .models import CleaningType, JobPhoto, Post


def menu_groups():
    """The list under "Services" in the header: every main service with its own types."""
    types = Prefetch("types", CleaningType.objects.filter(active=True, from_calculator=False))
    return Service.objects.filter(active=True).prefetch_related(types)


def links(request):
    """For the header and footer. Nothing is read from the database until a template asks."""
    types = CleaningType.objects.filter(active=True, service__active=True, from_calculator=False)
    return {
        "menu_groups": menu_groups,
        "menu_services": Service.objects.filter(active=True).only("name", "slug"),
        "menu_types": types.select_related("service")[:8],
        "nav_suburbs": Suburb.objects.with_page().only("name", "slug"),
        "menu_suburbs": Suburb.objects.with_page().only("name", "slug")[:10],
        "has_posts": Post.objects.live().exists,
        "has_photos": JobPhoto.objects.live().exists,
    }
