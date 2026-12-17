from django.db import migrations


def load(apps, schema_editor):
    """Guide prices are the same as for commercial cleaning, until the owner sets them."""
    service = apps.get_model("bookings", "Service").objects.filter(slug="commercial-cleaning").first()
    if not service:
        return
    apps.get_model("website", "CleaningType").objects.get_or_create(
        slug="bakery-cleaning",
        defaults={
            "name": "Bakery cleaning",
            "service": service,
            "description": "Floors, benches, display cases and the shop area.",
            "small_price": 180,
            "average_price": 360,
            "large_price": 720,
            "time": "2-6 hours",
            "order": 12,
        },
    )


class Migration(migrations.Migration):
    dependencies = [("website", "0010_review"), ("bookings", "0017_customer_says")]
    operations = [migrations.RunPython(load, migrations.RunPython.noop)]
