from django.db import migrations

ICONS = {
    "A price before you book": "dollar",
    "A checklist for every room": "checklist",
    "Before and after photos": "camera",
    "Products that suit your home": "drop",
    "Checked and insured cleaners": "shield",
    "Cleaners who know local homes": "pin",
}
# Both describe how this website works.
NEW = [
    (
        "Book online, no account",
        "Choose a day and an arrival window, then send your request. You get a booking number straight away.",
        "See which times are free\nOnly your suburb, not your address",
        "calendar",
    ),
    (
        "Regular cleans cost less",
        "Choose weekly, fortnightly or monthly house cleaning, and the calculator shows the lower price "
        "before you book.",
        "Lower price for each visit\nHow often is up to you",
        "repeat",
    ),
]


def load(apps, schema_editor):
    Promise = apps.get_model("website", "Promise")
    for title, icon in ICONS.items():
        Promise.objects.filter(title=title).update(icon=icon)
    for order, (title, text, points, icon) in enumerate(NEW, start=7):
        Promise.objects.get_or_create(
            title=title, defaults={"text": text, "points": points, "icon": icon, "active": True, "order": order}
        )


class Migration(migrations.Migration):
    dependencies = [("website", "0008_promise_icon")]
    operations = [migrations.RunPython(load, migrations.RunPython.noop)]
