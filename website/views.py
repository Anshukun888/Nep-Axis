from django.conf import settings
from django.core.cache import cache
from django.http import JsonResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.utils.dateparse import parse_date
from django.views.decorators.cache import cache_control, never_cache
from django.views.decorators.http import require_GET

from bookings.availability import Calendar, day_problem, next_open_day, short_date
from bookings.forms import MAX_BATHROOMS, MAX_BEDROOMS, BookingForm
from bookings.legal import PRIVACY_DATE, TERMS_DATE
from bookings.models import HOUSE_CLEANING_SLUG, Booking, BusinessSettings, Extra, Frequency, Service, Suburb
from bookings.pricing import work_out_price
from bookings.services import BookingProblem, create_booking
from bookings.suburb_list import suggestions

from .models import CleaningType, JobPhoto, Post, Promise, Question, Review

# Examples on the price page: name, then bedrooms and bathrooms.
HOME_SIZES = [
    ("1 bedroom, 1 bathroom", (1, 1)),
    ("2 bedrooms, 1 bathroom", (2, 1)),
    ("3 bedrooms, 2 bathrooms", (3, 2)),
    ("4 bedrooms, 2 bathrooms", (4, 2)),
]


def cleaning_types():
    return list(CleaningType.objects.filter(active=True, service__active=True).select_related("service"))


def review_context(reviews):
    average = sum(review.rating for review in reviews) / len(reviews) if reviews else 0
    return {"reviews": reviews, "average": average}


def show_home(request, form, status=200, quote=""):
    """The home page. After a mistake in the booking form it comes back with everything still filled in."""
    suburbs = list(Suburb.objects.filter(active=True))
    services = list(Service.objects.filter(active=True))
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
        "suburbs": [suburb.name for suburb in suburbs],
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
        "questions": Question.objects.filter(active=True, on_home=True),
        "service_list": services,
        "types": cleaning_types(),
        "quote": quote,
    } | review_context(list(Review.objects.live()))
    return render(request, "website/home.html", context, status=status)


def home(request):
    """Links on other pages fill in the form.

    /?service=house-cleaning&suburb=newtown for a booking, /?quote=gym-cleaning for a quote.
    """
    suburb = Suburb.objects.filter(active=True, slug=request.GET.get("suburb", "")).first()
    initial = {"service": request.GET.get("service", ""), "suburb": suburb.name if suburb else ""}
    return show_home(request, BookingForm(initial=initial), quote=request.GET.get("quote", ""))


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
            message = "This day is already fully booked for this job."

    suggestion = None
    if message:
        # Look after the chosen day first, then from tomorrow.
        other = next_open_day(service, settings_row, after=day) or next_open_day(service, settings_row)
        if other:
            suggestion = {"date": other.isoformat(), "label": short_date(other)}
    return JsonResponse({"message": message, "slots": slots, "suggestion": suggestion})


@cache_control(max_age=3600)
@require_GET
def suburb_list(request):
    """The suggestions under the suburb box. The browser asks once, when somebody starts to type."""
    return JsonResponse({"suburbs": suggestions()})


@never_cache
@require_GET
def booking_done(request, token):
    booking = get_object_or_404(Booking.objects.select_related("service", "slot"), token=token)
    return render(request, "website/booking_done.html", {"booking": booking})


def services(request):
    return render(request, "website/services.html", {"services": Service.objects.filter(active=True), "types": cleaning_types()})


def service(request, slug):
    service = get_object_or_404(Service, active=True, slug=slug)
    context = {
        "service": service,
        "extras": Extra.objects.filter(active=True),
        "discounts": Frequency.objects.filter(active=True, discount_percent__gt=0)
        if slug == HOUSE_CLEANING_SLUG
        else [],
        "types": [item for item in cleaning_types() if item.service_id == service.pk and not item.from_calculator],
        "others": Service.objects.filter(active=True).exclude(pk=service.pk),
        "photos": JobPhoto.objects.live().filter(service=service),
    }
    return render(request, "website/service.html", context)


def prices(request):
    services = list(Service.objects.filter(active=True))
    frequencies = list(Frequency.objects.filter(active=True))
    house = next((item for item in services if item.slug == HOUSE_CLEANING_SLUG and item.has_online_price), None)
    regular = []
    if house and any(item.discount_percent for item in frequencies):
        regular = [
            (size, [work_out_price(house, *rooms, frequency=item)[1] for item in frequencies])
            for size, rooms in HOME_SIZES
        ]
    context = {
        "guides": [
            {"service": item, "rows": [(size, work_out_price(item, *rooms)[1]) for size, rooms in HOME_SIZES]}
            for item in services
            if item.has_online_price
        ],
        "types": cleaning_types(),
        "quoted": [item for item in services if not item.has_online_price],
        "extras": Extra.objects.filter(active=True),
        "frequencies": frequencies,
        "regular": regular,
    }
    return render(request, "website/prices.html", context)


def suburbs(request):
    return render(request, "website/suburbs.html", {"suburbs": Suburb.objects.filter(active=True)})


def suburb(request, slug):
    suburb = get_object_or_404(Suburb.objects.with_page(), slug=slug)
    context = {
        "suburb": suburb,
        "nearby": suburb.nearby.with_page(),
        "services": Service.objects.filter(active=True),
    }
    return render(request, "website/suburb.html", context)


def about(request):
    context = {
        "services": Service.objects.filter(active=True),
        "suburb_count": Suburb.objects.filter(active=True).count(),
        "promises": Promise.objects.filter(active=True),
    }
    return render(request, "website/about.html", context)


def contact(request):
    return render(request, "website/contact.html", {"suburbs": Suburb.objects.filter(active=True)})


def questions(request):
    return render(request, "website/questions.html", {"questions": Question.objects.filter(active=True)})


def photos(request):
    return render(request, "website/photos.html", {"photos": JobPhoto.objects.live().select_related("service")})


def preview_reviews(request):
    """Only with DEBUG on: how the section looks before the first real review is in."""
    words = "This is where the words of a real customer go. Add them in the admin under Customer reviews."
    examples = [Review(name=f"Example {n}", rating=stars, text=words) for n, stars in enumerate([4, 5, 4, 3, 4], 1)]
    return render(request, "website/reviews_preview.html", review_context(examples))


def blog(request):
    return render(request, "website/blog.html", {"posts": Post.objects.live()})


def post(request, slug):
    # The owner can open a draft to check it.
    posts = Post.objects.all() if request.user.is_superuser else Post.objects.live()
    return render(request, "website/post.html", {"post": get_object_or_404(posts, slug=slug)})


def privacy(request):
    return render(request, "website/privacy.html", {"updated": PRIVACY_DATE})


def terms(request):
    return render(request, "website/terms.html", {"updated": TERMS_DATE})
