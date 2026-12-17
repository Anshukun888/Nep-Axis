"""Saves a booking from the public form, following the booking rules in CLAUDE.md."""

from django.db import transaction

from .availability import FULL, OPEN, TOO_LATE, Calendar, day_problem
from .emails import queue_emails, queue_status_email
from .models import HOUSE_CLEANING_SLUG, Booking, BookingExtra, BusinessSettings, Customer, EmailLog, Suburb
from .phones import normalise_phone
from .pricing import work_out_price

SLOT_PROBLEMS = {
    FULL: "Sorry, this time has just been taken. Please choose another one.",
    TOO_LATE: "This job takes longer than one arrival window. Please choose an earlier start.",
}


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
    if typed["email"].lower() != customer.email:
        notes.append(f"Email: {typed['email']}")
    return "Typed on the booking form, different from the saved customer:\n" + "\n".join(notes) if notes else ""


@transaction.atomic
def create_booking(data):
    """Check the place again and save, one booking at a time, so two people cannot take the last place."""
    settings_row = BusinessSettings.lock()
    service, day, slot = data["service"], data["date"], data["slot"]

    problem = day_problem(day, settings_row)
    if problem:
        raise BookingProblem("date", problem)
    state = Calendar(day, day).status(day, slot, service)
    if state != OPEN:
        raise BookingProblem("slot", SLOT_PROBLEMS[state])

    customer = find_customer(data["phone"], data["email"])
    notes = different_details(customer, data) if customer else ""
    if not customer:
        customer = Customer.objects.create(name=data["name"], phone=data["phone"], email=data["email"])

    suburb = Suburb.objects.filter(active=True, name__iexact=data["suburb"]).first()
    auto_confirm = (
        service.slug == HOUSE_CLEANING_SLUG
        and service.can_auto_confirm
        and settings_row.auto_confirm
        and suburb is not None
    )
    frequency = data["frequency"] if service.slug == HOUSE_CLEANING_SLUG else None
    extras = list(data["extras"])
    breakdown, total = work_out_price(service, data["bedrooms"], data["bathrooms"], extras, frequency)

    booking = Booking.objects.create(
        customer=customer,
        # The address typed now, which can differ from the saved customer's.
        contact_email=data["email"].lower(),
        service=service,
        bedrooms=data["bedrooms"],
        bathrooms=data["bathrooms"],
        frequency=frequency,
        suburb=suburb.name if suburb else data["suburb"],
        date=day,
        slot=slot,
        price_breakdown=breakdown,
        total=total,
        status=Booking.Status.CONFIRMED if auto_confirm else Booking.Status.NEW,
        staff_notes=notes,
    )
    BookingExtra.objects.bulk_create(BookingExtra(booking=booking, extra=extra) for extra in extras)
    queue_status_email(booking)
    queue_emails(booking, EmailLog.Kind.OWNER_NEW)
    return booking


@transaction.atomic
def answer_booking(pk, status):
    """Confirm or decline a New booking and email the customer. Returns None if it was already answered."""
    booking = Booking.objects.select_for_update().get(pk=pk)
    if booking.status != Booking.Status.NEW:
        return None
    booking.status = status
    booking.save(update_fields=["status", "updated_at"])
    queue_status_email(booking)
    return booking
