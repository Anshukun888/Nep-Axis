from django.db import migrations

# title, text, points, active
PROMISES = [
    (
        "A price before you book",
        "You see an estimate from your rooms and extras. If the place needs more work than usual, "
        "we tell you the new price before we start.",
        "Every line of the price shown\nYou know any new price before we start",
        True,
    ),
    (
        "A checklist for every room",
        "The team brings the equipment and works through a room checklist. Then you walk through with us, "
        "and anything missed gets cleaned before we leave.",
        "Equipment included\nChecked with you at the end",
        True,
    ),
    (
        "Before and after photos",
        "Would you like a record of the work? Ask when we confirm your booking, and we will take photos "
        "before we start and after we finish.",
        "Available when you ask\nSee what was cleaned",
        True,
    ),
    (
        "Products that suit your home",
        "Do you have allergies, pets or a surface that needs care? Tell us before the day, "
        "so we can plan which products to bring.",
        "Tell us about sensitivities\nAsk us what we use",
        True,
    ),
    # Off until the owner confirms them. These are facts customers rely on.
    (
        "Checked and insured cleaners",
        "We check each cleaner's identity and background, and make sure they are insured, "
        "before they work in your home.",
        "Identity checked\nBackground checked\nInsured",
        False,
    ),
    (
        "Cleaners who know local homes",
        "Our cleaners live and work in Melbourne, and know what property managers look for at the end of a lease.",
        "Local team\nUsed to rental inspections",
        False,
    ),
]


def load(apps, schema_editor):
    Promise = apps.get_model("website", "Promise")
    for order, (title, text, points, active) in enumerate(PROMISES, start=1):
        Promise.objects.create(title=title, text=text, points=points, active=active, order=order)


class Migration(migrations.Migration):
    dependencies = [("website", "0001_promise")]

    operations = [migrations.RunPython(load, migrations.RunPython.noop)]
