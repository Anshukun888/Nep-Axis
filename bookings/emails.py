"""Emails about bookings.

Every email gets a row in EmailLog together with the booking, and is sent after the database save has finished.
When sending fails, the booking stays saved and staff see the failed row in the admin.
"""

import logging
from datetime import timedelta
from functools import partial

from django.conf import settings
from django.core.mail import EmailMultiAlternatives, get_connection
from django.db import transaction
from django.db.models import Q
from django.template.loader import render_to_string
from django.urls import reverse
from django.utils import timezone

from .models import Booking, BusinessSettings, EmailLog
from .pricing import count

logger = logging.getLogger(__name__)
Kind = EmailLog.Kind

REMIND_AFTER = timedelta(hours=24)
# If the computer stops halfway through sending, the email can be tried again after this long.
CLAIM_TIME = timedelta(minutes=2)

KIND_FOR_STATUS = {
    Booking.Status.NEW: Kind.RECEIVED,
    Booking.Status.CONFIRMED: Kind.CONFIRMED,
    Booking.Status.DECLINED: Kind.DECLINED,
    Booking.Status.CANCELLED: Kind.CANCELLED,
}

# Subject, heading and text. No customer name: the saved name may belong to someone else with the same phone.
CUSTOMER_TEXT = {
    Kind.RECEIVED: (
        "We have your booking request {number}",
        "We have your request",
        "The office will check it and get back to you. The time is yours once we confirm it.",
    ),
    Kind.CONFIRMED: (
        "Your booking {number} is confirmed",
        "Your booking is confirmed",
        "We will see you on the day. The office will ask you for the street address.",
    ),
    Kind.DECLINED: (
        "We cannot take your booking {number}",
        "We cannot take this booking",
        "Sorry, we cannot do this job at the time you chose. Contact us and we will look for another time.",
    ),
    Kind.CANCELLED: (
        "Your booking {number} is cancelled",
        "Your booking is cancelled",
        "Contact us if you would like another time.",
    ),
}


def full_url(path):
    return settings.SITE_URL + path


def owner_address():
    business = BusinessSettings.load()
    return business.alert_email or settings.EMAIL_HOST_USER or business.email


def address_for(kind, booking):
    if kind in CUSTOMER_TEXT:
        return booking.contact_email or booking.customer.email
    return owner_address()


def is_outdated(log):
    """True for a customer email that no longer matches the booking, such as "confirmed" after a cancellation."""
    return log.kind in CUSTOMER_TEXT and KIND_FOR_STATUS.get(log.booking.status) != log.kind


def waiting_bookings():
    """New bookings nobody has answered for a day."""
    return (
        Booking.objects.filter(status=Booking.Status.NEW, created_at__lte=timezone.now() - REMIND_AFTER)
        .select_related("customer", "service", "slot")
        .order_by("created_at")
    )


def queue_emails(booking, *kinds):
    """Note the emails now and send them once the save has finished. Skips people without an address."""
    logs = []
    for kind in kinds:
        recipient = address_for(kind, booking)
        if recipient:
            logs.append(EmailLog.objects.create(booking=booking, kind=kind, recipient=recipient))
    if logs:
        transaction.on_commit(partial(send_emails, [log.pk for log in logs]), robust=True)
    return logs


def queue_status_email(booking):
    """Tell the customer about the booking's status. Done jobs send nothing."""
    kind = KIND_FOR_STATUS.get(booking.status)
    return queue_emails(booking, kind) if kind else []


def booking_details(booking):
    """Labels and values for the table in an email."""
    rooms = [count(booking.bedrooms, "bedroom"), count(booking.bathrooms, "bathroom")]
    details = [
        ("Booking number", booking.number),
        ("Service", booking.service.name),
        ("Rooms", ", ".join(rooms) if booking.bedrooms or booking.bathrooms else ""),
        ("Extras", ", ".join(extra.name for extra in booking.extras.all())),
        ("How often", booking.frequency.name if booking.frequency else ""),
        ("Day", f"{booking.date:%A} {booking.date.day} {booking.date:%B %Y}"),
        ("Arrival window", str(booking.slot)),
        ("Suburb", booking.suburb),
    ]
    return [(label, value) for label, value in details if value]


def build(log, connection):
    context = {"business": BusinessSettings.load(), "booking": log.booking}
    if log.booking:
        context["details"] = booking_details(log.booking)
    if log.kind in CUSTOMER_TEXT:
        subject, heading, text = CUSTOMER_TEXT[log.kind]
        subject = subject.format(number=log.booking.number)
        context |= {"heading": heading, "text": text, "link": full_url(log.booking.get_absolute_url())}
        context["terms_link"] = full_url(reverse("terms"))
        template = "customer"
    elif log.kind == Kind.OWNER_NEW:
        if log.booking.customer_says:
            context["details"].append(("Customer says", log.booking.get_customer_says_display()))
        waiting = log.booking.status == Booking.Status.NEW
        subject = f"New booking {log.booking.number}" + (" is waiting for your answer" if waiting else "")
        path = reverse("office_booking", args=[log.booking.pk])
        context |= {"waiting": waiting, "link": full_url(path)}
        template = "owner_new"
    else:
        bookings = list(waiting_bookings())
        subject = f"Bookings waiting for your answer: {len(bookings)}"
        path = reverse("office_home")
        context |= {"bookings": bookings, "link": full_url(path)}
        template = "reminder"
    message = EmailMultiAlternatives(
        subject,
        render_to_string(f"emails/{template}.txt", context),
        to=[log.recipient],
        connection=connection,
    )
    message.attach_alternative(render_to_string(f"emails/{template}.html", context), "text/html")
    return message


def claim(pk):
    """Only one process may send an email, so nothing goes out twice."""
    now = timezone.now()
    free = Q(claimed_at=None) | Q(claimed_at__lt=now - CLAIM_TIME)
    return EmailLog.objects.exclude(status=EmailLog.Status.SENT).filter(free, pk=pk).update(claimed_at=now) == 1


def send_emails(pks):
    """Send the noted emails. Never raises an email error: it is saved on the row instead."""
    logs = EmailLog.objects.select_related(
        "booking__customer", "booking__service", "booking__slot", "booking__frequency"
    )
    connection = get_connection()
    connection_error = None
    try:
        connection.open()
    except Exception as error:  # Anything can go wrong here: no internet, a wrong password, a blocked port.
        connection_error = error
    try:
        for pk in pks:
            if not claim(pk):
                continue
            log = logs.get(pk=pk)
            try:
                if connection_error:
                    raise connection_error
                build(log, connection).send()
            except Exception as error:
                log.status, log.error = EmailLog.Status.FAILED, f"{type(error).__name__}: {error}"[:1000]
                # The error text can hold a customer's address, so only its type goes to the log.
                logger.error("Email %s (%s) was not sent: %s", log.pk, log.kind, type(error).__name__)
            else:
                log.status, log.error, log.sent_at = EmailLog.Status.SENT, "", timezone.now()
            log.claimed_at = None
            log.save(update_fields=["status", "error", "sent_at", "claimed_at"])
    finally:
        try:
            connection.close()
        except Exception as error:
            logger.warning("The email connection did not close cleanly: %s", type(error).__name__)
