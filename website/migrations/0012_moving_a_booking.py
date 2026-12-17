from django.db import migrations

OLD = "Yes. Call the office the day before and we will find another arrival window."
NEW = (
    "Yes. Call or message us, and we will find another arrival window. It is free until 2 days before your clean. "
    "After that a fee may apply. The terms and conditions show how much."
)


def forwards(apps, schema_editor):
    apps.get_model("website", "Question").objects.filter(answer=OLD).update(answer=NEW)


def backwards(apps, schema_editor):
    apps.get_model("website", "Question").objects.filter(answer=NEW).update(answer=OLD)


class Migration(migrations.Migration):
    dependencies = [("website", "0011_bakery_cleaning")]
    operations = [migrations.RunPython(forwards, backwards)]
