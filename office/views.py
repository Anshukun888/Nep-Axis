from collections import Counter
from datetime import timedelta
from functools import wraps
from urllib.parse import urlencode

from django.contrib import messages
from django.contrib.admin.views.decorators import staff_member_required
from django.core.exceptions import PermissionDenied
from django.core.paginator import Paginator
from django.db.models import Q, Sum
from django.http import Http404
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse
from django.utils import timezone
from django.utils.dateparse import parse_date
from django.views.decorators.cache import never_cache
from django.views.decorators.http import require_GET, require_http_methods

from bookings.availability import Calendar, bookable_range
from bookings.emails import KIND_FOR_STATUS
from bookings.models import Booking, BusinessSettings, EmailLog
from bookings.services import BookingProblem, can_change, change_status, create_booking

from .forms import StaffBookingForm, StaffDetailsForm

Status = Booking.Status

# Status, button text, and the question to ask first. No question means one tap is enough.
ACTIONS = [
    (Status.CONFIRMED, "Confirm", ""),
    (Status.DONE, "Mark as done", ""),
    (Status.DECLINED, "Decline", "Decline this booking?"),
    (Status.CANCELLED, "Cancel", "Cancel this booking?"),
]


def office_page(permission):
    """Only logged-in staff with this permission. Pages hold customer details, so browsers must not keep them."""

    def decorate(view):
        @wraps(view)
        def check(request, *args, **kwargs):
            if not request.user.has_perm(permission):
                raise PermissionDenied
            return view(request, *args, **kwargs)

        return never_cache(staff_member_required(check, login_url="office_login"))

    return decorate


def all_bookings():
    return Booking.objects.select_related("customer", "service", "slot", "frequency").with_returning()


def mark_clashes(bookings):
    """What staff must know before they confirm a new booking.

    clash: a confirmed job has this time. overlap: a longer job may still be running.
    others: how many more requests are waiting for the same time.
    """
    new = [booking for booking in bookings if booking.status == Status.NEW]
    if not new:
        return
    days = [booking.date for booking in new]
    calendar = Calendar(min(days), max(days))
    waiting = Booking.objects.filter(status=Status.NEW, date__range=(min(days), max(days)))
    same_time = Counter(waiting.values_list("date", "slot"))
    for booking in new:
        booking.clash = calendar.is_booked(booking.date, booking.slot)
        booking.overlap = not booking.clash and calendar.overlaps(booking.date, booking.slot, booking.service)
        booking.others = 0 if booking.clash else same_time[booking.date, booking.slot_id] - 1


def add_actions(bookings):
    mark_clashes(bookings)
    for booking in bookings:
        booking.actions = [
            {"status": status, "label": label, "ask": question}
            for status, label, question in ACTIONS
            if can_change(booking, status) and not (status == Status.CONFIRMED and booking.clash)
        ]
    return bookings


@require_GET
@office_page("bookings.view_booking")
def home(request):
    today = timezone.localdate()
    by_time = all_bookings().order_by("date", "slot__start_time", "id")
    jobs = by_time.filter(status__in=[Status.CONFIRMED, Status.DONE])
    sections = [
        ("Waiting for your answer", by_time.filter(status=Status.NEW), "Nothing is waiting. New bookings show here."),
        ("Today", jobs.filter(date=today), "No jobs today."),
        (
            "Next 7 days",
            jobs.filter(date__gt=today, date__lte=today + timedelta(days=7)),
            "No confirmed jobs in the next 7 days.",
        ),
        ("Past jobs to mark as done", by_time.filter(status=Status.CONFIRMED, date__lt=today), ""),
    ]
    sections = [
        {"title": title, "bookings": add_actions(list(rows)), "empty": empty} for title, rows, empty in sections
    ]
    tiles = [
        {"name": section["title"], "number": len(section["bookings"]), "link": f"#list-{place}"}
        for place, section in enumerate(sections[:3], 1)
    ]
    tiles[0]["alert"] = tiles[0]["number"] > 0
    if request.user.is_superuser:
        done = Booking.objects.filter(status=Status.DONE, date__year=today.year, date__month=today.month)
        income = done.aggregate(sum=Sum("total"))["sum"] or 0
        tiles.append({"name": "Income this month", "money": income, "link": reverse("admin:index")})
    context = {
        "today": today,
        "tiles": tiles,
        "sections": [section for section in sections if section["bookings"] or section["empty"]],
        "failed_emails": EmailLog.objects.filter(status=EmailLog.Status.FAILED).count(),
    }
    return render(request, "office/home.html", context)


def typed_day(text):
    """A day from the address bar, or None."""
    try:
        day = parse_date(text)
    except ValueError:
        return None
    return day if day and 2000 <= day.year <= 2100 else None


@require_GET
@office_page("bookings.view_booking")
def week(request):
    """Seven days with every arrival window: who is coming, and what is still free."""
    today = timezone.localdate()
    chosen = typed_day(request.GET.get("day", "")) or today
    monday = chosen - timedelta(days=chosen.weekday())
    days = [monday + timedelta(days=n) for n in range(7)]
    calendar = Calendar(days[0], days[-1])
    first, last = bookable_range(BusinessSettings.load())
    jobs = {}
    for item in all_bookings().filter(date__range=(days[0], days[-1])).exclude(status__in=Booking.FREES_PLACE):
        start = calendar.position[item.slot_id]
        for number in range(start, start + item.service.slots_needed):
            jobs.setdefault((item.date, number), []).append({"booking": item, "goes_on": number > start})
    used = {number for _, number in jobs}
    rows = [number for number, slot in enumerate(calendar.slots) if slot.active or number in used]

    def window(day, number):
        here = jobs.get((day, number), [])
        free = calendar.slots[number].active and calendar.starting[day][number] < calendar.teams
        return {
            "slot": calendar.slots[number],
            "jobs": here,
            "can_add": free and first <= day <= last and day not in calendar.days_off,
        }

    context = {
        "days": [
            {
                "date": day,
                "past": day < today,
                "today": day == today,
                "off": day in calendar.days_off,
                "windows": [window(day, number) for number in rows],
            }
            for day in days
        ],
        "rows": len(rows) + 1,
        "before": monday - timedelta(days=7),
        "after": monday + timedelta(days=7),
        "this_week": days[0] <= today <= days[-1],
    }
    return render(request, "office/week.html", context)


SEARCH = "booking_search"


@require_http_methods(["GET", "POST"])
@office_page("bookings.view_booking")
def bookings(request):
    """Every booking, with a search and a filter.

    The search words are sent by POST and kept in the session, so names and phone numbers never appear in a web
    address, the browser history or the server logs. "found" in the address keeps them while turning pages.
    """
    chosen = request.GET.get("status", "")
    if request.method == "POST":
        request.session[SEARCH] = request.POST.get("q", "").strip()[:100]
        query = {"status": chosen, "found": 1} if request.session[SEARCH] else {"status": chosen}
        return redirect(f"{reverse('office_bookings')}?{urlencode({k: v for k, v in query.items() if v})}")
    words = request.session.get(SEARCH, "") if request.GET.get("found") else ""
    rows = all_bookings().order_by("-date", "slot__start_time", "-id")
    if chosen in Status.values:
        rows = rows.filter(status=chosen)
    if words:
        fields = ["number", "customer__name", "customer__email", "contact_email", "suburb", "street_address"]
        found = Q()
        for field in fields:
            found |= Q(**{f"{field}__icontains": words})
        digits = "".join(letter for letter in words if letter.isdecimal()).lstrip("0")  # Saved as +61..., without the 0
        if len(digits) >= 3:
            found |= Q(customer__phone_normalised__contains=digits)
        rows = rows.filter(found)
    page = Paginator(rows, 25).get_page(request.GET.get("page"))
    add_actions(page.object_list)
    context = {"page": page, "q": words, "found": "1" if words else "", "chosen": chosen, "statuses": [("", "All"), *Status.choices]}
    return render(request, "office/bookings.html", context)


@office_page("bookings.view_booking")
def booking(request, pk):
    item = get_object_or_404(all_bookings(), pk=pk)
    form = StaffDetailsForm(request.POST or None, instance=item)
    if request.method == "POST":
        if not request.user.has_perm("bookings.change_booking"):
            raise PermissionDenied
        if form.is_valid():
            item.save(update_fields=["street_address", "staff_notes", "updated_at"])
            messages.success(request, "Saved.")
            return redirect("office_booking", pk=pk)
    add_actions([item])
    history = item.customer.bookings.exclude(pk=pk).select_related("service", "slot")
    context = {"booking": item, "form": form, "history": history, "emails": item.emails.all()}
    return render(request, "office/booking.html", context)


def tell_about_email(request, item):
    """Say what happened to the customer's email."""
    if item.status not in KIND_FOR_STATUS:
        return
    log = item.emails.filter(kind=KIND_FOR_STATUS[item.status]).first()
    if not log:
        messages.warning(request, "There is no email address, so please call the customer.")
    elif log.status == EmailLog.Status.SENT:
        messages.success(request, f"An email was sent to {log.recipient}.")
    else:
        messages.error(request, "The email to the customer was not sent. Please call them.")


@office_page("bookings.change_booking")
def status(request, pk, status):
    question = next((question for value, _, question in ACTIONS if value == status), None)
    if question is None:
        raise Http404
    item = get_object_or_404(all_bookings(), pk=pk)
    if request.method != "POST":
        if not question or not can_change(item, status):
            return redirect("office_booking", pk=pk)
        return render(request, "office/ask.html", {"booking": item, "question": question})
    try:
        changed = change_status(pk, status)
    except BookingProblem as problem:
        messages.error(request, f"{item.number} was not confirmed. {problem.message}")
        return redirect("office_booking", pk=pk)
    if changed:
        messages.success(request, f"{changed.number}: {changed.get_status_display()}.")
        tell_about_email(request, changed)
    else:
        item.refresh_from_db()
        messages.warning(request, f"{item.number} was not changed. It is {item.get_status_display().lower()}.")
    return redirect("office_home") if request.POST.get("back") == "home" else redirect("office_booking", pk=pk)


@office_page("bookings.add_booking")
def add(request):
    # The week page links here with a day and an arrival window
    slot = request.GET.get("slot", "")
    initial = {"date": typed_day(request.GET.get("date", "")), "slot": slot if slot.isdecimal() else None}
    form = StaffBookingForm(request.POST or None, initial=initial)
    if request.method == "POST" and form.is_valid():
        try:
            item = create_booking(form.cleaned_data, by_staff=True)
        except BookingProblem as problem:
            form.add_error(problem.field, problem.message)
        else:
            messages.success(request, f"{item.number} is saved.")
            tell_about_email(request, item)
            return redirect("office_booking", pk=item.pk)
    return render(request, "office/add.html", {"form": form})


@require_GET
@office_page("bookings.view_booking")
def charts(request):
    if not request.user.is_superuser:
        raise PermissionDenied  # Income is for the owner only.
    return redirect("admin:index")  # The charts are on the dashboard now.
