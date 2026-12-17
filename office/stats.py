"""Numbers for the charts. They cover this month and the 11 before it."""

from collections import Counter, defaultdict
from datetime import date, datetime

from django.db.models import Count, Sum
from django.db.models.functions import TruncMonth
from django.utils import timezone

from bookings.models import Booking

MONTHS = 12
TOP_SUBURBS = 8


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


def chart_data():
    months = last_months()
    first_day = months[0]
    first_moment = timezone.make_aware(datetime(first_day.year, first_day.month, 1))
    received = Booking.objects.filter(created_at__gte=first_moment)
    wanted = received.exclude(status__in=Booking.FREES_PLACE)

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
    }
