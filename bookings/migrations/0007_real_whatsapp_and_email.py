from django.db import migrations


def load(apps, schema_editor):
    """The client's real details. Anything the owner already typed in the admin is left alone."""
    rows = apps.get_model("bookings", "BusinessSettings").objects
    rows.filter(whatsapp_number="").update(whatsapp_number="+61 411 596 701")
    rows.filter(email="hello@nepaxis.example").update(email="Nepaxis063@gmail.com")


class Migration(migrations.Migration):
    dependencies = [("bookings", "0006_emails")]

    operations = [migrations.RunPython(load, migrations.RunPython.noop)]
