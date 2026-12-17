from django.conf import settings
from django.core.cache import cache
from django.http import JsonResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.utils.dateparse import parse_date
from django.views.decorators.cache import never_cache
from django.views.decorators.http import require_GET

from bookings.availability import Calendar, day_problem, next_open_day, short_date
from bookings.forms import MAX_BATHROOMS, MAX_BEDROOMS, BookingForm
from bookings.models import HOUSE_CLEANING_SLUG, Booking, BusinessSettings, Service, Suburb
from bookings.services import BookingProblem, create_booking

from .models import Promise


def show_home(request, form, status=200):
    """The home page. After a mistake in the booking form it comes back with everything still filled in."""
    suburbs = list(Suburb.objects.filter(active=True).values_list("name", flat=True))
    page_data = {
        "services": {
            service.slug: {
                "name": service.name,
                "base": service.base_price,
                "bedroom": service.price_per_bedroom,
                "bathroom": service.price_per_bathroom,
                "repeats": service.slug == HOUSE_CLEANING_SLUG,
            }
            for service in form.fields["service"].queryset
        },
        "frequencies": {
            item.pk: {"name": item.name, "percent": item.discount_percent}
            for item in form.fields["frequency"].queryset
        },
        "extras": {
            item.pk: {"name": item.name, "price": item.price, "perBedroom": item.per_bedroom}
            for item in form.fields["extras"].queryset
        },
        "suburbs": suburbs,
        "phone": form.settings_row.phone,
        "maxBedrooms": MAX_BEDROOMS,
        "maxBathrooms": MAX_BATHROOMS,
    }
    context = {
        "on_home": True,
        "form": form,
        "page_data": page_data,
        "suburbs": suburbs,
        "promises": Promise.objects.filter(active=True),
        "service_list": list(Service.objects.filter(active=True).values("slug", "name", "description")),
    }
    return render(request, "website/home.html", context, status=status)


def home(request):
    return show_home(request, BookingForm())


def visitor_address(request):
    if settings.BEHIND_PROXY:
        # The proxy adds the real address at the end. Anything before it can be faked.
        return request.META.get("HTTP_X_FORWARDED_FOR", "").split(",")[-1].strip() or "unknown"
    return request.META.get("REMOTE_ADDR", "unknown")


def too_many_requests(request):
    key = f"booking-requests:{visitor_address(request)}"
    cache.add(key, 0, timeout=3600)
    return cache.incr(key) > settings.BOOKINGS_PER_HOUR


@never_cache
def book(request):
    if request.method != "POST":
        return redirect("home")
    form = BookingForm(request.POST)
    if not form.is_valid():
        return show_home(request, form, status=400)
    if form.cleaned_data["website"]:
        form.add_error(None, "We could not send this request. Please call us to book.")
        return show_home(request, form, status=400)
    if too_many_requests(request):
        form.add_error(None, "Too many booking requests from this connection. Please try again later or call us.")
        return show_home(request, form, status=429)
    try:
        booking = create_booking(form.cleaned_data)
    except BookingProblem as problem:
        form.add_error(problem.field, problem.message)
        return show_home(request, form, status=409)
    return redirect(booking)


@never_cache
@require_GET
def availability(request):
    """Arrival windows for one day and service, for the booking forms."""
    service = Service.objects.filter(active=True, slug=request.GET.get("service", "")).first()
    try:
        day = parse_date(request.GET.get("date", ""))
    except ValueError:
        day = None
    if not service or not day:
        return JsonResponse({"error": "Choose a service and a day."}, status=400)

    settings_row = BusinessSettings.load()
    message = day_problem(day, settings_row)
    slots = []
    if not message:
        statuses = Calendar(day, day).statuses(day, service)
        slots = [{"id": slot.pk, "status": status} for slot, status in statuses]
        if not any(slot["status"] == "open" for slot in slots):
            message = "This day is full for this job."

    suggestion = None
    if message:
        # Look after the chosen day first, then from tomorrow.
        other = next_open_day(service, settings_row, after=day) or next_open_day(service, settings_row)
        if other:
            suggestion = {"date": other.isoformat(), "label": short_date(other)}
    return JsonResponse({"message": message, "slots": slots, "suggestion": suggestion})


@never_cache
@require_GET
def booking_done(request, token):
    booking = get_object_or_404(Booking.objects.select_related("service", "slot"), token=token)
    return render(request, "website/booking_done.html", {"booking": booking})
