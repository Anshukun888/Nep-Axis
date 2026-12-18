"""Which days and arrival windows are free."""

from collections import Counter, defaultdict
from datetime import timedelta

from django.utils import timezone

from .models import Booking, BusinessSettings, DayOff, TimeSlot

OPEN, FULL, TOO_LATE = "open", "full", "too_late"


def short_date(day):
    return f"{day:%a} {day.day} {day:%b}"


def bookable_range(settings_row):
    """First and last day the public can book. No past dates and no same-day bookings."""
    today = timezone.localdate()
    return today + timedelta(days=1), today + timedelta(days=settings_row.booking_days_ahead)


class Calendar:
    """Free windows between two dates, read from the database once.

    A confirmed job closes the window it starts in. A request nobody has answered closes nothing,
    unless with_new is True. A longer job can still be running in the next window. That does not
    close it on the website, because the office decides, but overlaps() tells the office.
    """

    def __init__(self, first, last, *, ignore_booking=None, with_new=False):
        self.teams = BusinessSettings.load().teams
        # Switched-off windows stay in this list, so a long job cannot jump over one.
        self.slots = list(TimeSlot.objects.all())
        self.days_off = set(DayOff.objects.filter(date__range=(first, last)).values_list("date", flat=True))
        self.position = {slot.pk: index for index, slot in enumerate(self.slots)}
        self.starting, self.running = defaultdict(Counter), defaultdict(Counter)
        statuses = [*Booking.HOLDS_PLACE, Booking.Status.NEW] if with_new else Booking.HOLDS_PLACE
        bookings = Booking.objects.filter(date__range=(first, last), status__in=statuses)
        if ignore_booking:
            bookings = bookings.exclude(pk=ignore_booking)
        for day, slot_id, length in bookings.values_list("date", "slot_id", "service__slots_needed"):
            start = self.position[slot_id]
            self.starting[day][start] += 1
            self.running[day].update(range(start, start + length))

    def is_booked(self, day, slot):
        """True when as many jobs start in this window as there are teams."""
        return self.starting[day][self.position[slot.pk]] >= self.teams

    def overlaps(self, day, slot, service):
        """True when every team may be at another job during some part of this one."""
        start = self.position[slot.pk]
        return any(self.running[day][i] >= self.teams for i in range(start, start + service.slots_needed))

    def status(self, day, slot, service):
        start = self.position.get(slot.pk)
        if start is None or not self.slots[start].active or self.is_booked(day, slot):
            return FULL
        needed = range(start, start + service.slots_needed)
        if needed.stop > len(self.slots) or not all(self.slots[i].active for i in needed):
            return TOO_LATE
        return OPEN

    def statuses(self, day, service):
        return [(slot, self.status(day, slot, service)) for slot in self.slots if slot.active]

    def is_open(self, day, service):
        return day not in self.days_off and any(state == OPEN for _, state in self.statuses(day, service))


def next_open_day(service, settings_row, after=None):
    """The first bookable day with room for this service, or None."""
    first, last = bookable_range(settings_row)
    if after and after >= last:
        return None  # Also keeps a date such as 9999-12-31 from going past the last date Python knows
    day = max(first, after + timedelta(days=1)) if after else first
    calendar = Calendar(first, last)
    while day <= last:
        if calendar.is_open(day, service):
            return day
        day += timedelta(days=1)
    return None


def day_problem(day, settings_row):
    """Why the public cannot book this day, or "" when they can."""
    first, last = bookable_range(settings_row)
    if day < first:
        return "Please choose a day from tomorrow onwards."
    if day > last:
        return f"Bookings are open until {short_date(last)}. Please choose an earlier day."
    if DayOff.objects.filter(date=day).exists():
        return "We are closed on this day. Please choose another day."
    return ""
