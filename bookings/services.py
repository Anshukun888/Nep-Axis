"""Saves and answers bookings, following the booking rules in CLAUDE.md."""

from django.db import transaction
from django.utils import timezone

from .availability import FULL, OPEN, TOO_LATE, Calendar, day_problem
from .emails import queue_emails, queue_status_email
from .legal import TERMS_DATE
from .models import HOUSE_CLEANING_SLUG, Booking, BookingExtra, BusinessSettings, Customer, EmailLog, Suburb
from .phones import normalise_phone
from .pricing import office_price, work_out_price

SLOT_PROBLEMS = {
    FULL: "This time is already booked. Please choose another time.",
    TOO_LATE: "This job takes longer than one arrival window. Please choose an earlier start.",
}


ALREADY_BOOKED = "This time is already booked by a confirmed job. Decline this booking, or move it to another time first."


class BookingProblem(Exception):
    """The booking cannot be saved. `field` is the form field to show the message under."""

    def __init__(self, field, message):
        super().__init__(message)
        self.field = field
        self.message = message


def find_customer(phone, email):
    """A returning customer has the same phone, or else the same email."""
    customers = Customer.objects.order_by("pk")
    return (
        customers.filter(phone_normalised=normalise_phone(phone)).first()
        or customers.filter(email=email.strip().lower()).exclude(email="").first()
    )


def different_details(customer, typed):
    """What the form says when it differs from the saved customer.

    The saved customer is never changed here: anyone could type somebody else's phone number.
    """
    notes = []
    if typed["name"].casefold() != customer.name.casefold():
        notes.append(f"Name: {typed['name']}")
    if normalise_phone(typed["phone"]) != customer.phone_normalised:
        notes.append(f"Phone: {typed['phone']}")
    if typed["email"] and typed["email"].lower() != customer.email:
        notes.append(f"Email: {typed['email']}")
    return "Typed on the booking form, different from the saved customer:\n" + "\n".join(notes) if notes else ""


@transaction.atomic
def create_booking(data, *, by_staff=False):
    """Check the place again and save, one booking at a time, so two people cannot take the last place.

    Staff bookings can also carry an address, notes, a typed price and a confirmed status.
    """
    settings_row = BusinessSettings.lock()
    service, day, slot = data["service"], data["date"], data["slot"]

    problem = day_problem(day, settings_row)
    if problem:
        raise BookingProblem("date", problem)
    # The form carries a fresh key. Sending the same form twice opens the booking that is already there.
    key = data.get("form_key")
    sent_before = key and Booking.objects.filter(token=key).first()
    if sent_before:
        same_person = sent_before.contact_email == data["email"].lower() and sent_before.customer == find_customer(
            data["phone"], data["email"]
        )
        if same_person and (sent_before.service, sent_before.date, sent_before.slot) == (service, day, slot):
            return sent_before
        key = None  # The form was changed, or someone else sent the same key. This is another booking.

    state = Calendar(day, day).status(day, slot, service)
    if state != OPEN:
        raise BookingProblem("slot", SLOT_PROBLEMS[state])

    customer = find_customer(data["phone"], data["email"])
    notes = different_details(customer, data) if customer else ""
    if not customer:
        customer = Customer.objects.create(name=data["name"], phone=data["phone"], email=data["email"])

    suburb = Suburb.objects.filter(active=True, name__iexact=data["suburb"]).first()
    confirmed = data["confirmed"] if by_staff else (
        service.slug == HOUSE_CLEANING_SLUG
        and service.can_auto_confirm
        and settings_row.auto_confirm
        and suburb is not None
        # Nobody else is waiting for this time, and no longer job is still running.
        and not Calendar(day, day, with_new=True).overlaps(day, slot, service)
    )
    frequency = data["frequency"] if service.slug == HOUSE_CLEANING_SLUG else None
    extras = list(data.get("extras", []))  # Only the office can add extras.
    breakdown, total = [], None
    if by_staff and data["total"] is not None:
        breakdown, total = office_price(data["total"]), data["total"]
    elif service.has_online_price:
        breakdown, total = work_out_price(service, data["bedrooms"], data["bathrooms"], extras, frequency)
    if by_staff:
        notes = "\n\n".join(filter(None, [data["staff_notes"], notes]))

    booking = Booking.objects.create(
        **({"token": key} if key else {}),
        customer=customer,
        # The address typed now, which can differ from the saved customer's.
        contact_email=data["email"].lower(),
        customer_says=data.get("customer_says", ""),
        accepted_terms=None if by_staff else TERMS_DATE,
        service=service,
        bedrooms=data["bedrooms"],
        bathrooms=data["bathrooms"],
        frequency=frequency,
        suburb=suburb.name if suburb else data["suburb"],
        street_address=data["street_address"] if by_staff else "",
        date=day,
        slot=slot,
        price_breakdown=breakdown,
        total=total,
        status=Booking.Status.CONFIRMED if confirmed else Booking.Status.NEW,
        staff_notes=notes,
    )
    BookingExtra.objects.bulk_create(BookingExtra(booking=booking, extra=extra) for extra in extras)
    queue_status_email(booking)
    if not by_staff:
        queue_emails(booking, EmailLog.Kind.OWNER_NEW)
    return booking


# Which status a booking must have before it can move to the next one.
ALLOWED_FROM = {
    Booking.Status.CONFIRMED: [Booking.Status.NEW],
    Booking.Status.DECLINED: [Booking.Status.NEW],
    Booking.Status.CANCELLED: [Booking.Status.NEW, Booking.Status.CONFIRMED],
    Booking.Status.DONE: [Booking.Status.CONFIRMED],
}


def can_change(booking, status):
    if status == Booking.Status.DONE and booking.date > timezone.localdate():
        return False  # A future job would count as income too early.
    return booking.status in ALLOWED_FROM.get(status, [])


def has_clash(booking):
    """True when confirmed jobs already fill the time of this booking."""
    return Calendar(booking.date, booking.date, ignore_booking=booking.pk).is_booked(booking.date, booking.slot)


@transaction.atomic
def change_status(pk, status):
    """Move a booking to a new status and email the customer. Returns None when that is not possible.

    Raises BookingProblem when confirming would put more jobs in one window than there are teams.
    """
    if status == Booking.Status.CONFIRMED:
        BusinessSettings.lock()
    booking = Booking.objects.select_for_update().get(pk=pk)
    if not can_change(booking, status):
        return None
    if status == Booking.Status.CONFIRMED and has_clash(booking):
        raise BookingProblem("slot", ALREADY_BOOKED)
    booking.status = status
    booking.save(update_fields=["status", "updated_at"])
    queue_status_email(booking)
    return booking
