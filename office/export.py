"""The whole database as one Excel file, with a sheet for each table."""

from datetime import date, datetime, time
from decimal import Decimal

from django.apps import apps
from django.db import models
from django.utils import timezone
from openpyxl import Workbook
from openpyxl.cell.cell import ILLEGAL_CHARACTERS_RE, TYPE_STRING
from openpyxl.styles import Font, PatternFill
from openpyxl.utils import get_column_letter

# A booking's extras are in a column of the bookings. Logins, passwords and the counts of limits.py are never exported.
SKIP_MODELS = {"bookings.BookingExtra", "bookings.RequestCount"}
# The token opens a customer's private page.
SKIP_FIELDS = {"token", "claimed_at", "last_reminder_on"}
FIRST = ["bookings.Booking", "bookings.Customer"]
WIDEST = 60


def tables():
    found = {m._meta.label: m for app in ["bookings", "website"] for m in apps.get_app_config(app).get_models()}
    return [found[name] for name in [*FIRST, *(n for n in found if n not in FIRST)] if name not in SKIP_MODELS]


def plain(field, item):
    """The value of one field as Excel can show it."""
    if field.is_relation:
        return str(getattr(item, field.name) or "")
    value = getattr(item, field.name)
    if field.choices:
        return getattr(item, f"get_{field.name}_display")()
    if isinstance(value, bool):
        return "Yes" if value else "No"
    if isinstance(value, datetime):
        return timezone.localtime(value).replace(tzinfo=None)  # Excel has no time zones. This is Sydney time.
    if isinstance(field, models.JSONField):
        return ", ".join(f"{line['label']}: {line['amount']}" for line in value or [])
    if value is None or isinstance(value, (int, Decimal, date, time)):
        return value
    return str(value)


def columns(model):
    """Name and reader for every column."""
    fields = [f for f in model._meta.concrete_fields if f.name not in SKIP_FIELDS]
    found = [(f.verbose_name, lambda item, f=f: plain(f, item)) for f in fields]
    if model._meta.label == "bookings.Booking":
        place = [f.name for f in fields].index("customer") + 1
        found[place:place] = [
            ("customer phone", lambda item: item.customer.phone),
            ("customer email", lambda item: item.contact_email or item.customer.email),
        ]
        found.append(("extras", lambda item: ", ".join(str(extra) for extra in item.extras.all())))
    return [(name[0].upper() + name[1:], read) for name, read in found]


def put(cell, value):
    """Text stays text. A name such as "=1+1" typed by a visitor must never run as a formula."""
    if isinstance(value, str):
        cell.value = ILLEGAL_CHARACTERS_RE.sub("", value)
        cell.data_type = TYPE_STRING
        return
    cell.value = value
    if isinstance(value, Decimal):
        cell.number_format = "#,##0.00"
    elif isinstance(value, datetime):
        cell.number_format = "d mmm yyyy h:mm"
    elif isinstance(value, date):
        cell.number_format = "ddd d mmm yyyy"


def fill(sheet, names, rows):
    widths = [len(name) + 4 for name in names]
    sheet.append(names)
    for cell in sheet[1]:
        cell.font = Font(bold=True, color="FFFFFF")
        cell.fill = PatternFill("solid", fgColor="0B2A4A")
    for number, row in enumerate(rows, 2):
        for place, value in enumerate(row):
            cell = sheet.cell(number, place + 1)
            put(cell, value)
            longest = 18 if isinstance(value, (date, datetime)) else len(str(value or "")) + 2
            widths[place] = min(WIDEST, max(widths[place], longest))
    for place, width in enumerate(widths, 1):
        sheet.column_dimensions[get_column_letter(place)].width = width
    sheet.freeze_panes = "A2"
    sheet.auto_filter.ref = sheet.dimensions


def build_workbook():
    book = Workbook()
    book.remove(book.active)
    for model in tables():
        items = model.objects.select_related(*[f.name for f in model._meta.concrete_fields if f.is_relation])
        if model._meta.label == "bookings.Booking":
            items = items.prefetch_related("extras")
        found = columns(model)
        title = str(model._meta.verbose_name_plural).capitalize()[:31]
        fill(book.create_sheet(title), [name for name, _ in found], ([read(i) for _, read in found] for i in items))
    return book
