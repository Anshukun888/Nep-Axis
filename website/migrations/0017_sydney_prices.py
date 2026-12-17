from decimal import Decimal

from django.db import migrations

# Guide prices compared with Sydney price guides in December 2026. Only the ones above the usual Sydney price
# go down. The rest stay. A price the owner has already changed in the admin is left alone.
PRICES = {
    "commercial-cleaning": ((180, 360, 720), (130, 260, 390)),
    "bakery-cleaning": ((180, 360, 720), (130, 260, 390)),
    "office-cleaning": ((135, 250, 450), (90, 180, 280)),
    "strata-cleaning": ((270, 495, 900), (150, 350, 500)),
    "post-construction-cleaning": ((270, 450, 720), (250, 400, 700)),
    "childcare-cleaning": ((135, 270, 540), (130, 195, 260)),
    "school-cleaning": ((180, 450, 810), (180, 290, 390)),
    "gym-cleaning": ((135, 315, 630), (90, 150, 260)),
    "ndis-cleaning": ((105, 170, 285), (105, 145, 175)),
    "aged-care-cleaning": ((105, 180, 285), (105, 145, 175)),
    "oven-cleaning": ((70, 115, 195), (70, 95, 150)),
    "upholstery-cleaning": ((105, 195, 340), (90, 150, 280)),
    "mattress-cleaning": ((70, 115, 270), (70, 115, 180)),
    "rug-cleaning": ((70, 135, 315), (60, 95, 140)),
    "pressure-washing": ((135, 270, 495), (135, 270, 390)),
    "exterior-cleaning": ((270, 405, 540), (180, 290, 390)),
    "air-conditioner-cleaning": ((80, 195, 540), (80, 180, 540)),
    "mould-removal": ((195, 540, 1260), (150, 300, 900)),
    "car-interior-cleaning": ((80, 180, 360), (80, 180, 250)),
}
# No promise about an inspection, about stains or mould, or about being a registered NDIS provider.
TEXTS = {
    "end-of-lease-cleaning": ("The whole home, ready for your final inspection.", "The whole home, cleaned when you move out."),
    "ndis-cleaning": (
        "House cleaning for people with an NDIS plan. Ask us how payment works.",
        "House cleaning for people with an NDIS plan. Ask us first if your plan can pay for it.",
    ),
    "mattress-cleaning": ("Dust and stains cleaned out of your mattress.", "Vacuumed, and stains treated with care."),
    "mould-removal": (
        "Mould cleaned off walls, ceilings and wet areas.",
        "Visible mould cleaned off walls, ceilings and wet areas.",
    ),
}
FIELDS = ["small_price", "average_price", "large_price"]


def change(old, new):
    def run(apps, schema_editor):
        types = apps.get_model("website", "CleaningType").objects
        for slug, rows in PRICES.items():
            before, after = (dict(zip(FIELDS, map(Decimal, rows[n]))) for n in [old, new])
            types.filter(slug=slug, **before).update(**after)
        for slug, words in TEXTS.items():
            types.filter(slug=slug, description=words[old]).update(description=words[new])

    return run


class Migration(migrations.Migration):
    dependencies = [("website", "0016_review_help")]
    operations = [migrations.RunPython(change(0, 1), change(1, 0))]
