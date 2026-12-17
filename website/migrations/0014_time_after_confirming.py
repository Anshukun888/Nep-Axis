from django.db import migrations

OLD = "you get a booking number and your time is held. We check the request, and you get an email when it is confirmed."
NEW = "you get a booking number. We check the request, and the time is yours when you get our email that it is confirmed."


def change(old, new):
    def run(apps, schema_editor):
        for item in apps.get_model("website", "Question").objects.filter(answer__contains=old):
            item.answer = item.answer.replace(old, new)
            item.save(update_fields=["answer"])

    return run


class Migration(migrations.Migration):
    dependencies = [("website", "0013_types_in_order_of_use")]
    operations = [migrations.RunPython(change(OLD, NEW), change(NEW, OLD))]
