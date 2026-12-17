import uuid

import django.core.validators
from django.db import migrations, models


class Migration(migrations.Migration):
    """Adds the token without a unique rule. 0004 fills it for old bookings and 0005 makes it unique."""

    dependencies = [("bookings", "0002_sample_data")]

    operations = [
        migrations.AddField(
            model_name="booking",
            name="token",
            field=models.UUIDField(default=uuid.uuid4, editable=False, null=True),
        ),
        migrations.AddField(
            model_name="businesssettings",
            name="booking_days_ahead",
            field=models.PositiveSmallIntegerField(
                default=90,
                help_text="How many days ahead customers can book on the website.",
                validators=[
                    django.core.validators.MinValueValidator(1),
                    django.core.validators.MaxValueValidator(365),
                ],
            ),
        ),
    ]
