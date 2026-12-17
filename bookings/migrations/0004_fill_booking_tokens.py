import uuid

from django.db import migrations


def fill(apps, schema_editor):
    Booking = apps.get_model("bookings", "Booking")
    for pk in Booking.objects.values_list("pk", flat=True):
        Booking.objects.filter(pk=pk).update(token=uuid.uuid4())


class Migration(migrations.Migration):
    dependencies = [("bookings", "0003_booking_token_and_days_ahead")]

    operations = [migrations.RunPython(fill, migrations.RunPython.noop)]
