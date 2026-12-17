"""Numbers for the owner's dashboard."""

from collections import Counter, defaultdict
from datetime import date, datetime, timedelta

from django.db.models import Avg, Count, Min, Sum
from django.db.models.functions import ExtractIsoWeekDay, TruncMonth
from django.utils import timezone

from bookings.models import Booking, TimeSlot

MONTHS = 12
TOP_SUBURBS = 8
# Address bar, button text, and the number of days. None means everything.
PERIODS = [("30", "30 days", 30), ("90", "90 days", 90), ("365", "12 months", 365), ("all", "All time", None)]
WEEKDAYS = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"]


def last_months():
    today = timezone.localdate()
    index = today.year * 12 + today.month - 1
    return [date(i // 12, i % 12 + 1, 1) for i in range(index - MONTHS + 1, index + 1)]


def customers_by_month():
    """Two counters by month: customers booking for the first time, and customers who booked before that month."""
    months = defaultdict(set)
    for customer, created in Booking.objects.values_list("customer_id", "created_at"):
        months[customer].add(timezone.localtime(created).date().replace(day=1))
    new, returning = Counter(), Counter()
    for used in months.values():
        first = min(used)
        new[first] += 1
        returning.update(used - {first})
    return new, returning


def chart_data(days=None, everything=False):
    """By month: always this month and the 11 before it. The other charts: the chosen days, or the same 12 months."""
    months = last_months()
    first_day = months[0]
    first_moment = timezone.make_aware(datetime(first_day.year, first_day.month, 1))
    received = Booking.objects.filter(created_at__gte=first_moment)
    chosen = received
    if everything:
        chosen = Booking.objects.all()
    elif days:
        chosen = Booking.objects.filter(created_at__gte=start_of(days))
    wanted = chosen.exclude(status__in=Booking.FREES_PLACE)

    per_month = {
        row["month"].date(): row["count"]
        for row in received.order_by().annotate(month=TruncMonth("created_at")).values("month").annotate(count=Count("id"))
    }
    income = {
        row["month"]: float(row["sum"] or 0)
        for row in Booking.objects.filter(
            status=Booking.Status.DONE, date__gte=first_day, date__lte=timezone.localdate()
        )
        .order_by()
        .annotate(month=TruncMonth("date"))
        .values("month")
        .annotate(sum=Sum("total"))
    }
    new, returning = customers_by_month()

    def top(field, limit=None):
        rows = wanted.order_by().values_list(field).annotate(count=Count("id")).order_by("-count", field)[:limit]
        return {"labels": [row[0] for row in rows], "series": [{"name": "Bookings", "values": [row[1] for row in rows]}]}

    statuses = dict(chosen.order_by().values_list("status").annotate(count=Count("id")))
    weekdays = dict(
        wanted.order_by().annotate(weekday=ExtractIsoWeekDay("date")).values_list("weekday").annotate(count=Count("id"))
    )
    times = dict(wanted.order_by().values_list("slot").annotate(count=Count("id")))
    slots = TimeSlot.objects.all()

    def bars(names, values):
        return {"labels": names, "series": [{"name": "Bookings", "values": values}]}

    labels = [f"{month:%b %Y}" for month in months]

    def monthly(**series):
        return {
            "labels": labels,
            "series": [{"name": name, "values": [values.get(m, 0) for m in months]} for name, values in series.items()],
        }

    return {
        "bookings": monthly(Bookings=per_month),
        "income": monthly(Income=income),
        "customers": monthly(New=new, Returning=returning),
        "services": top("service__name"),
        "suburbs": top("suburb", TOP_SUBURBS),
        "statuses": bars(Booking.Status.labels, [statuses.get(value, 0) for value in Booking.Status.values]),
        "times": bars([str(slot) for slot in slots], [times.get(slot.pk, 0) for slot in slots]),
        "weekdays": bars(WEEKDAYS, [weekdays.get(number, 0) for number in range(1, 8)]),
    }


def start_of(days):
    """The first moment of the last `days` days, today included."""
    first = timezone.localdate() - timedelta(days=days - 1)
    return timezone.make_aware(datetime(first.year, first.month, first.day))


CHARTS = [
    # Key, title, what it counts, first column of the table, and whether it follows the chosen period
    ("bookings", "Bookings received per month", "All requests, by the day they came in.", "Month", False),
    ("income", "Income per month", "Done jobs only, by the day of the job.", "Month", False),
    ("customers", "New and returning customers", "A customer counts as new in their first month.", "Month", False),
    ("statuses", "Bookings by status", "All requests in the chosen time.", "Status", True),
    ("services", "Popular services", "Without declined and cancelled bookings.", "Service", True),
    ("suburbs", "Top suburbs", "Without declined and cancelled bookings.", "Suburb", True),
    ("weekdays", "Busiest days of the week", "By the day of the job.", "Day", True),
    ("times", "Popular arrival times", "Without declined and cancelled bookings.", "Time", True),
]


def chart_cards(data):
    cards = []
    for key, title, note, first, follows in CHARTS:
        series = data[key]["series"]
        cards.append(
            {
                "key": key,
                "title": title,
                "note": note,
                "first": first,
                "follows": follows,
                "names": [line["name"] for line in series],
                "rows": list(zip(data[key]["labels"], zip(*(line["values"] for line in series)))),
                "has_data": any(any(line["values"]) for line in series),
                "money": key == "income",
            }
        )
    return cards


def numbers(first=None, last=None):
    """The main numbers between two days. No days means everything."""
    today = timezone.localdate()
    received, done = Booking.objects.all(), Booking.objects.filter(status=Booking.Status.DONE, date__lte=last or today)
    firsts = Booking.objects.order_by().values("customer").annotate(first=Min("created_at"))
    if first:
        start = timezone.make_aware(datetime(first.year, first.month, first.day))
        after = last + timedelta(days=1)
        end = timezone.make_aware(datetime(after.year, after.month, after.day))
        received = received.filter(created_at__gte=start, created_at__lt=end)
        done = done.filter(date__gte=first)
        firsts = firsts.filter(first__gte=start, first__lt=end)
    money = done.aggregate(sum=Sum("total"), average=Avg("total"))
    answered = received.exclude(status=Booking.Status.NEW).count()
    accepted = received.filter(status__in=Booking.HOLDS_PLACE).count()
    return {
        "received": received.count(),
        "income": money["sum"] or 0,
        "average": money["average"] or 0,
        "done": done.count(),
        "customers": firsts.count(),
        "accepted": round(100 * accepted / answered) if answered else None,
    }


def dashboard(period=None):
    """Everything on the owner's first page."""
    key, _, days = next((item for item in PERIODS if item[0] == period), PERIODS[0])
    today = timezone.localdate()
    if days:
        first = today - timedelta(days=days - 1)
        now, before = numbers(first, today), numbers(first - timedelta(days=days), first - timedelta(days=1))
    else:
        now, before = numbers(), None

    def tile(name, value, **more):
        tile = {"name": name, "value": now[value], **more}
        if before:
            tile["change"] = now[value] - before[value]
            tile["up"] = tile["change"] > 0
            tile["size"] = abs(tile["change"])
        return tile

    ahead = Booking.objects.filter(status=Booking.Status.CONFIRMED, date__gte=today)
    data = chart_data(days, everything=not days)
    return {
        "period": key,
        "periods": PERIODS,
        "compared": f"the {days} days before" if days else "",
        "tiles": [
            tile("Income", "income", money=True, note="Done jobs"),
            tile("Bookings received", "received"),
            tile("Jobs done", "done"),
            tile("New customers", "customers"),
            {"name": "Average per job", "value": now["average"], "money": True, "note": "Done jobs"},
            {"name": "Accepted", "value": now["accepted"], "percent": True, "note": "Of the requests you answered"},
            {"name": "Waiting for your answer", "value": Booking.objects.filter(status=Booking.Status.NEW).count(), "note": "Right now", "link": "new"},
            {"name": "Confirmed jobs ahead", "value": ahead.count(), "worth": ahead.aggregate(sum=Sum("total"))["sum"] or 0, "link": "confirmed"},
        ],
        "charts": chart_cards(data),
        "chart_data": data,
        "latest": Booking.objects.select_related("customer", "service", "slot").order_by("-id")[:8],
    }
