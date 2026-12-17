from django.db import migrations


def load(apps, schema_editor):
    """The client's real number. A number the owner already typed in the admin is left alone."""
    rows = apps.get_model("bookings", "BusinessSettings").objects
    rows.filter(phone="(03) 5550 0142").update(phone="+61 411 596 701")


class Migration(migrations.Migration):
    dependencies = [("bookings", "0007_real_whatsapp_and_email")]

    operations = [migrations.RunPython(load, migrations.RunPython.noop)]
