"""Replaces the sample prices with prices at or below the Australian average, as the client asked.

Compared in December 2026 with the price guides of cleaningsearch.com.au, thequoteyard.com.au,
calibrecleaning.com.au and maid2match.com.au. A price the owner already changed in the admin is left alone.
"""

from django.db import migrations

# slug: old (base, bedroom, bathroom), new (base, bedroom, bathroom)
PRICES = {
    "end-of-lease-cleaning": ((190, 95, 60), (140, 50, 45)),
    "house-cleaning": ((70, 30, 35), (60, 25, 25)),
    "disinfectant-and-deep-cleaning": ((150, 60, 45), (130, 45, 35)),
}
EXTRAS = {"Oven": (65, 55), "Inside windows": (18, 15), "Fridge": (35, 30)}
TIMES = {
    "end-of-lease-cleaning": "4 to 8 hours",
    "house-cleaning": "2 to 4 hours",
    "commercial-cleaning": "depends on the site",
    "disinfectant-and-deep-cleaning": "4 to 7 hours",
}


def fields(values):
    return dict(zip(["base_price", "price_per_bedroom", "price_per_bathroom"], values))


def load(apps, schema_editor):
    Service, Extra = (apps.get_model("bookings", name).objects for name in ["Service", "Extra"])
    for slug, (old, new) in PRICES.items():
        Service.filter(slug=slug, **fields(old)).update(**fields(new))
    for name, (old, new) in EXTRAS.items():
        Extra.filter(name=name, price=old).update(price=new)
    for slug, time in TIMES.items():
        Service.filter(slug=slug, usual_time="").update(usual_time=time)


class Migration(migrations.Migration):
    dependencies = [("bookings", "0014_usual_time")]

    operations = [migrations.RunPython(load, migrations.RunPython.noop)]
