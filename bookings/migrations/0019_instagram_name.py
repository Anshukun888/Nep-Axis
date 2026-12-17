from django.db import migrations


def load(apps, schema_editor):
    """The client's account. A name the owner already typed in the admin is left alone."""
    rows = apps.get_model("bookings", "BusinessSettings").objects
    rows.filter(instagram="").update(instagram="nepaxiscleaning99")


class Migration(migrations.Migration):
    dependencies = [("bookings", "0018_terms_settings")]

    operations = [migrations.RunPython(load, migrations.RunPython.noop)]
