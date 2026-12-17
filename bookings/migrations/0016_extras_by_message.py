from django.db import migrations

# The public calculator has no extras any more, so the texts must not send people there for them.
TEXTS = [
    ("Service", "good_to_know", "are extras in the calculator.", "cost extra. Message us to add them."),
    ("Suburb", "tips", "Add the oven in the calculator if it", "Ask us to add the oven if it"),
    (
        "Suburb",
        "about",
        "Add the oven, fridge or windows when you book, and not on the day.",
        "If you want the oven, fridge or windows done too, tell us before the day.",
    ),
    (
        "Suburb",
        "tips",
        "Choose all your extras in the calculator before you book.",
        "Message us about any extras as soon as you book.",
    ),
]


def change(apps, texts):
    for model, field, old, new in texts:
        for row in apps.get_model("bookings", model).objects.filter(**{f"{field}__contains": old}):
            setattr(row, field, getattr(row, field).replace(old, new))
            row.save(update_fields=[field])


def forwards(apps, schema_editor):
    change(apps, TEXTS)


def backwards(apps, schema_editor):
    change(apps, [(model, field, new, old) for model, field, old, new in TEXTS])


class Migration(migrations.Migration):
    dependencies = [("bookings", "0015_market_prices")]
    operations = [migrations.RunPython(forwards, backwards)]
