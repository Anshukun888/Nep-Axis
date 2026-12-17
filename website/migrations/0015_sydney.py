from django.db import migrations


def change(old, new):
    def run(apps, schema_editor):
        for item in apps.get_model("website", "Promise").objects.filter(text__contains=old):
            item.text = item.text.replace(old, new)
            item.save(update_fields=["text"])

    return run


class Migration(migrations.Migration):
    dependencies = [("website", "0014_time_after_confirming")]
    operations = [migrations.RunPython(change("Melbourne", "Sydney"), change("Sydney", "Melbourne"))]
