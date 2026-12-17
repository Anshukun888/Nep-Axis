from django import template
from django.utils.html import format_html

from bookings.models import Booking
from office.menu import cards_for

register = template.Library()

# Drawn on a 24 x 24 grid
ICONS = {
    "today": "M4 11.5 12 4l8 7.5M6 10v10h12V10M10 20v-6h4v6",
    "week": "M4 6h16v14H4zM4 10.5h16M8 3v5M16 3v5M9 14v3M15 14v3",
    "list": "M9 6h11M9 12h11M9 18h11M4 6h.01M4 12h.01M4 18h.01",
    "plus": "M12 5v14M5 12h14",
    "chart": "M5 20v-8M12 20V4M19 20v-5",
    "gear": "M4 7h9M17 7h3M4 17h3M11 17h9M15 9a2 2 0 1 0 0-4 2 2 0 0 0 0 4zM9 19a2 2 0 1 0 0-4 2 2 0 0 0 0 4z",
    "people": "M9 11a3.5 3.5 0 1 0 0-7 3.5 3.5 0 0 0 0 7zM2.5 20a6.5 6.5 0 0 1 13 0M16 4.5a3.5 3.5 0 0 1 0 6.5M18 14.5a6.5 6.5 0 0 1 3.5 5.5",
    "mail": "M4 5h16a1 1 0 0 1 1 1v12a1 1 0 0 1-1 1H4a1 1 0 0 1-1-1V6a1 1 0 0 1 1-1zM3.5 7l8.5 6 8.5-6",
    "tag": "M3 12V4h8l10 10-8 8zM7.5 8.5h.01",
    "percent": "M19 5 5 19M7 9a2 2 0 1 0 0-4 2 2 0 0 0 0 4zM17 19a2 2 0 1 0 0-4 2 2 0 0 0 0 4z",
    "off": "M12 21a9 9 0 1 0 0-18 9 9 0 0 0 0 18zM5.6 5.6l12.8 12.8",
    "clock": "M12 21a9 9 0 1 0 0-18 9 9 0 0 0 0 18zM12 7v5l3 2",
    "pin": "M20 10c0 6.5-8 12-8 12s-8-5.5-8-12a8 8 0 0 1 16 0zM15 10a3 3 0 1 1-6 0 3 3 0 0 1 6 0",
    "star": "m12 3 2.7 5.8 6.3.7-4.7 4.3 1.3 6.2L12 16.9 6.4 20l1.3-6.2L3 9.5l6.3-.7z",
    "photo": "M4 5h16v14H4zM4 16l5-5 4 4 2.5-2.5L20 17M15.5 9h.01",
    "help": "M12 21a9 9 0 1 0 0-18 9 9 0 0 0 0 18zM9.5 9.5a2.5 2.5 0 1 1 3.5 2.3c-.7.4-1 .9-1 1.7M12 16.5h.01",
    "check": "M20 6.5 9.5 17.5 4 12",
    "edit": "M4 20h4L19.5 8.5l-4-4L4 16zM13 7l4 4",
    "lock": "M6 11h12v9H6zM8.5 11V7.5a3.5 3.5 0 0 1 7 0V11",
    "web": "M12 21a9 9 0 1 0 0-18 9 9 0 0 0 0 18zM3 12h18M12 3c5 5.5 5 12.5 0 18M12 3c-5 5.5-5 12.5 0 18",
    "out": "M14 4h6v16h-6M4 12h11M11 8l4 4-4 4",
    "call": "M5 3h4l2 5-2.5 1.5a11 11 0 0 0 6 6L16 13l5 2v4a2 2 0 0 1-2 2A16 16 0 0 1 3 5a2 2 0 0 1 2-2z",
    "chat": "M4 20l1.3-4A8 8 0 1 1 8.5 19zM8.5 11.5h.01M12 11.5h.01M15.5 11.5h.01",
    "down": "M12 4v11M7.5 11l4.5 4.5 4.5-4.5M5 20h14",
    "search": "M10.5 17a6.5 6.5 0 1 0 0-13 6.5 6.5 0 0 0 0 13zM15.5 15.5 20 20",
    "back": "M15 5l-7 7 7 7",
    "next": "M9 5l7 7-7 7",
    "warning": "M12 4 2.5 20h19zM12 10v4.5M12 17h.01",
}


@register.simple_tag
def icon(name):
    return format_html(
        '<svg class="ico" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" '
        'stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="{}"/></svg>',
        ICONS[name],
    )


@register.simple_tag
def waiting_count():
    return Booking.objects.filter(status=Booking.Status.NEW).count()


@register.simple_tag
def settings_cards(user):
    return cards_for(user)
