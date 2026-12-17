from django.db import migrations

# Everyday cleans first, specialist jobs last. The owner can change the order in the admin.
ORDER = [
    "home-cleaning",
    "commercial-cleaning",
    "office-cleaning",
    "bakery-cleaning",
    "end-of-lease-cleaning",
    "deep-cleaning",
    "carpet-cleaning",
    "window-cleaning",
    "short-stay-cleaning",
    "oven-cleaning",
    "upholstery-cleaning",
    "strata-cleaning",
    "post-construction-cleaning",
    "childcare-cleaning",
    "school-cleaning",
    "gym-cleaning",
    "ndis-cleaning",
    "aged-care-cleaning",
    "tile-and-grout-cleaning",
    "mattress-cleaning",
    "rug-cleaning",
    "pressure-washing",
    "gutter-cleaning",
    "exterior-cleaning",
    "roof-cleaning",
    "solar-panel-cleaning",
    "mould-removal",
    "kitchen-exhaust-cleaning",
    "air-conditioner-cleaning",
    "pool-cleaning",
    "car-interior-cleaning",
    "water-damage-cleaning",
    "roof-restoration",
    "industrial-cleaning",
]


def forwards(apps, schema_editor):
    types = apps.get_model("website", "CleaningType").objects
    for number, slug in enumerate(ORDER, 1):
        types.filter(slug=slug).update(order=number)


class Migration(migrations.Migration):
    dependencies = [("website", "0012_moving_a_booking")]
    operations = [migrations.RunPython(forwards, migrations.RunPython.noop)]
