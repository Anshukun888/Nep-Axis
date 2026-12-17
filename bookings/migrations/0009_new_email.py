from django.db import migrations


def load(apps, schema_editor):
    """The client's new address. An address the owner already typed in the admin is left alone."""
    rows = apps.get_model("bookings", "BusinessSettings").objects
    rows.filter(email="Nepaxis063@gmail.com").update(email="nepaxis.cleaning@gmail.com")


class Migration(migrations.Migration):
    dependencies = [("bookings", "0008_real_phone")]

    operations = [migrations.RunPython(load, migrations.RunPython.noop)]
