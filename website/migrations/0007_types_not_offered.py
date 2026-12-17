from django.db import migrations

NOT_OFFERED = ["roof-restoration", "industrial-cleaning"]

# The public calculator has no extras any more.
TEXTS = [
    (
        "Question",
        "answer",
        "in the calculator and add the oven or inside windows if your agent asks for them.",
        "in the calculator, and tell us if your agent also asks for the oven or inside windows.",
    ),
    ("Promise", "text", "from your rooms and extras.", "from your rooms."),
]


def change(apps, texts):
    for model, field, old, new in texts:
        for row in apps.get_model("website", model).objects.filter(**{f"{field}__contains": old}):
            setattr(row, field, getattr(row, field).replace(old, new))
            row.save(update_fields=[field])


def forwards(apps, schema_editor):
    apps.get_model("website", "CleaningType").objects.filter(slug__in=NOT_OFFERED).update(active=False)
    change(apps, TEXTS)


def backwards(apps, schema_editor):
    apps.get_model("website", "CleaningType").objects.filter(slug__in=NOT_OFFERED).update(active=True)
    change(apps, [(model, field, new, old) for model, field, old, new in TEXTS])


class Migration(migrations.Migration):
    dependencies = [("website", "0006_first_cleaning_types")]
    operations = [migrations.RunPython(forwards, backwards)]
