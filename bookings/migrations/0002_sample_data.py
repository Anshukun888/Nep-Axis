"""Loads the sample data from static/js/booking-demo.js. Replace it when the client sends the real details."""

from datetime import time

from django.db import migrations
from django.utils.text import slugify

# name, description, base, per bedroom, per bathroom, slots, can auto-confirm, has online price
SERVICES = [
    (
        "End of lease cleaning",
        "The whole home: floors, kitchen, bathroom, windows and marks on the walls, ready for the inspection.",
        *(190, 95, 60, 2, False, True),
    ),
    (
        "House cleaning",
        "Dusting, floors, kitchen and bathroom on a weekly, fortnightly or monthly visit.",
        *(70, 30, 35, 1, True, True),
    ),
    (
        "Commercial cleaning",
        "Desks, floors and shared kitchens, before opening or after close.",
        *(0, 0, 0, 1, False, False),
    ),
    (
        "Disinfectant and deep cleaning",
        "A full scrub of the kitchen, bathroom and hard-to-reach spots, then disinfectant on benches, "
        "handles, taps and switches.",
        *(150, 60, 45, 2, False, True),
    ),
]
EXTRAS = [("Oven", 65, False), ("Inside windows", 18, True), ("Fridge", 35, False)]
FREQUENCIES = [("Once", 0), ("Weekly", 15), ("Fortnightly", 10), ("Monthly", 5)]
SUBURBS = (
    "Brunswick,Carlton,Coburg,Docklands,Essendon,Fitzroy,Footscray,Glen Waverley,Hawthorn,Northcote,"
    "Port Melbourne,Preston,Richmond,South Yarra,St Kilda,Sunshine,Werribee"
).split(",")
TIME_SLOTS = [(7, 10), (10, 13), (13, 16)]


def load(apps, schema_editor):
    def rows(name):
        return apps.get_model("bookings", name).objects

    for order, (name, text, base, bedroom, bathroom, slots, auto, online) in enumerate(SERVICES, start=1):
        rows("Service").get_or_create(
            slug=slugify(name),
            defaults={
                "name": name,
                "description": text,
                "base_price": base,
                "price_per_bedroom": bedroom,
                "price_per_bathroom": bathroom,
                "slots_needed": slots,
                "can_auto_confirm": auto,
                "has_online_price": online,
                "order": order,
            },
        )
    for name, price, per_bedroom in EXTRAS:
        rows("Extra").get_or_create(name=name, defaults={"price": price, "per_bedroom": per_bedroom})
    for name, discount in FREQUENCIES:
        rows("Frequency").get_or_create(name=name, defaults={"discount_percent": discount})
    for name in SUBURBS:
        rows("Suburb").get_or_create(slug=slugify(name), defaults={"name": name})
    for start, end in TIME_SLOTS:
        rows("TimeSlot").get_or_create(start_time=time(start), end_time=time(end))
    rows("BusinessSettings").get_or_create(
        pk=1,
        defaults={
            "teams": 2,
            "auto_confirm": False,
            "phone": "(03) 5550 0142",
            "email": "hello@nepaxis.example",
            "hours": "Monday to Sunday\n7 am to 6 pm",
        },
    )


class Migration(migrations.Migration):
    dependencies = [("bookings", "0001_initial")]

    # Going back leaves the rows alone. They go when 0001 drops the tables.
    operations = [migrations.RunPython(load, migrations.RunPython.noop)]
