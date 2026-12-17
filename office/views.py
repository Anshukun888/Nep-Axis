from datetime import timedelta
from functools import wraps

from django.contrib import messages
from django.contrib.admin.views.decorators import staff_member_required
from django.core.exceptions import PermissionDenied
from django.http import Http404
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone
from django.views.decorators.cache import never_cache
from django.views.decorators.http import require_GET

from bookings.emails import KIND_FOR_STATUS
from bookings.models import Booking, EmailLog
from bookings.services import BookingProblem, can_change, change_status, create_booking

from .forms import StaffBookingForm, StaffDetailsForm
from .stats import chart_data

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


def add_actions(bookings):
    for booking in bookings:
        booking.actions = [
            {"status": status, "label": label, "ask": question}
            for status, label, question in ACTIONS
            if can_change(booking, status)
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
    context = {
        "sections": [section for section in sections if section["bookings"] or section["empty"]],
        "failed_emails": EmailLog.objects.filter(status=EmailLog.Status.FAILED).count(),
    }
    return render(request, "office/home.html", context)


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
    changed = change_status(pk, status)
    if changed:
        messages.success(request, f"{changed.number}: {changed.get_status_display()}.")
        tell_about_email(request, changed)
    else:
        item.refresh_from_db()
        messages.warning(request, f"{item.number} was not changed. It is {item.get_status_display().lower()}.")
    return redirect("office_home") if request.POST.get("back") == "home" else redirect("office_booking", pk=pk)


@office_page("bookings.add_booking")
def add(request):
    form = StaffBookingForm(request.POST or None)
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
    data = chart_data()
    info = [
        ("bookings", "Bookings received per month", "All requests, by the day they came in."),
        ("income", "Income per month", "Done jobs only, by the day of the job."),
        ("customers", "New and returning customers per month", "A customer counts as new in their first month."),
        ("services", "Popular services", "Last 12 months, without declined and cancelled bookings."),
        ("suburbs", "Top suburbs", "Last 12 months, without declined and cancelled bookings."),
    ]
    items = []
    for key, title, note in info:
        series = data[key]["series"]
        rows = zip(data[key]["labels"], zip(*(line["values"] for line in series)))
        items.append(
            {
                "key": key,
                "title": title,
                "note": note,
                "names": [line["name"] for line in series],
                "rows": list(rows),
                "has_data": any(any(line["values"]) for line in series),
                "money": key == "income",
            }
        )
    return render(request, "office/charts.html", {"charts": items, "chart_data": data})
