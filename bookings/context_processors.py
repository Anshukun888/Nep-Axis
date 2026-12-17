from django.utils.functional import SimpleLazyObject

from .models import BusinessSettings


def business(request):
    """Contact details for the header, footer and every other page."""
    return {"business": SimpleLazyObject(BusinessSettings.load)}
