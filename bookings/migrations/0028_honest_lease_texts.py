from django.db import migrations

# Inside windows cost extra, and the agent decides about the inspection, so the texts must not say otherwise.
CHANGES = [
    (
        "description",
        "The whole home: floors, kitchen, bathroom, windows and marks on the walls, ready for the inspection.",
        "The whole home: floors, kitchen, bathroom and marks on the walls, for when you move out.",
    ),
    ("about", "room by room, so it is ready for your final inspection.", "room by room, before your final inspection."),
]


def change(old, new):
    def run(apps, schema_editor):
        for service in apps.get_model("bookings", "Service").objects.filter(slug="end-of-lease-cleaning"):
            for row in CHANGES:
                words = getattr(service, row[0])
                setattr(service, row[0], words.replace(row[old], row[new]))
            service.save(update_fields=[row[0] for row in CHANGES])

    return run


class Migration(migrations.Migration):
    dependencies = [("bookings", "0027_accepted_terms")]
    operations = [migrations.RunPython(change(1, 2), change(2, 1))]
