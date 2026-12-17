from django.db import migrations

BEST_FOR = {
    "end-of-lease-cleaning": "You are moving out of a rental and have a final inspection.",
    "house-cleaning": "You want regular help to keep your home clean.",
    "commercial-cleaning": "You need an office or another workplace cleaned.",
    "disinfectant-and-deep-cleaning": "Your kitchen or bathroom needs more than a regular clean.",
}


def load(apps, schema_editor):
    for slug, text in BEST_FOR.items():
        apps.get_model("bookings", "Service").objects.filter(slug=slug, best_for="").update(best_for=text)


class Migration(migrations.Migration):
    dependencies = [("bookings", "0012_guide_and_instagram")]

    operations = [migrations.RunPython(load, migrations.RunPython.noop)]
