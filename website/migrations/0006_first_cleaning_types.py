"""The 33 types of cleaning the client asked for, each under one of the four main services.

The guide prices are about 10% below the Australian averages published by cleaningsearch.com.au in
December 2026, because the client asked for average or lower. The owner must confirm them.
"""

from django.db import migrations

HOUSE, LEASE = "house-cleaning", "end-of-lease-cleaning"
WORK, DEEP = "commercial-cleaning", "disinfectant-and-deep-cleaning"

# name, slug, service, description, small, average and large price, usual time
# Types without prices are the main services. Their prices come from the calculator.
TYPES = [
    ("Home cleaning", "home-cleaning", HOUSE, "Regular or one-off cleaning of your home.", None, "2-4 hours"),
    ("Commercial cleaning", "commercial-cleaning", WORK, "Offices, shops and other workplaces.", (180, 360, 720), "2-6 hours"),
    ("Office cleaning", "office-cleaning", WORK, "Desks, floors and shared kitchens, daily, weekly or once.", (135, 250, 450), "1-4 hours"),
    ("Gym cleaning", "gym-cleaning", WORK, "Equipment, floors and change rooms.", (135, 315, 630), "1-3 hours"),
    ("Childcare cleaning", "childcare-cleaning", WORK, "Play areas, toys, kitchens and bathrooms.", (135, 270, 540), "2-4 hours"),
    ("School cleaning", "school-cleaning", WORK, "Classrooms, corridors and toilets.", (180, 450, 810), "3-6 hours"),
    ("End of lease cleaning", "end-of-lease-cleaning", LEASE, "The whole home, ready for your final inspection.", None, "4-8 hours"),
    ("Deep cleaning", "deep-cleaning", DEEP, "For a home that needs more than a regular clean.", None, "4-7 hours"),
    ("Carpet cleaning", "carpet-cleaning", HOUSE, "Carpets cleaned room by room, with care for stains.", (90, 180, 315), "1-3 hours"),
    ("Window cleaning", "window-cleaning", HOUSE, "Glass, frames and sills, inside and outside.", (135, 225, 360), "2-4 hours"),
    ("Strata cleaning", "strata-cleaning", WORK, "Entries, stairs and other shared areas.", (270, 495, 900), "3-6 hours"),
    ("Airbnb and short-stay cleaning", "short-stay-cleaning", HOUSE, "A clean between guests, ready for the next check-in.", (70, 135, 225), "1-3 hours"),
    ("Post-construction cleaning", "post-construction-cleaning", LEASE, "Dust and marks left after building work.", (270, 450, 720), "4-10 hours"),
    ("Gutter cleaning", "gutter-cleaning", HOUSE, "Leaves and dirt cleared from gutters and downpipes.", (135, 250, 450), "1-3 hours"),
    ("Pressure washing", "pressure-washing", HOUSE, "Driveways, decks, paths and outside walls.", (135, 270, 495), "2-5 hours"),
    ("Exterior cleaning", "exterior-cleaning", HOUSE, "Outside walls, windows, eaves and driveway.", (270, 405, 540), "3-6 hours"),
    ("Roof cleaning", "roof-cleaning", HOUSE, "Moss, lichen and dirt washed off your roof.", (270, 495, 810), "3-6 hours"),
    ("Roof restoration", "roof-restoration", HOUSE, "Cleaning, small repairs and a new coat for an older roof.", (2250, 3690, 5580), "2-5 days"),
    ("Solar panel cleaning", "solar-panel-cleaning", HOUSE, "Dust and bird marks cleaned off your panels.", (135, 225, 360), "1-3 hours"),
    ("Pool cleaning", "pool-cleaning", HOUSE, "Regular visits or a one-off clean of your pool.", (70, 140, 540), "45 min-2 hours"),
    ("Oven cleaning", "oven-cleaning", HOUSE, "A visit just for the oven. It costs less as an extra with another clean.", (70, 115, 195), "1-2 hours"),
    ("Upholstery cleaning", "upholstery-cleaning", HOUSE, "Sofas, armchairs and dining chairs.", (105, 195, 340), "1-3 hours"),
    ("NDIS cleaning", "ndis-cleaning", HOUSE, "House cleaning for people with an NDIS plan. Ask us how payment works.", (105, 170, 285), "2-3 hours"),
    ("Mould cleaning", "mould-removal", DEEP, "Mould cleaned off walls, ceilings and wet areas.", (195, 540, 1260), "2-8 hours"),
    ("Mattress cleaning", "mattress-cleaning", HOUSE, "Dust and stains cleaned out of your mattress.", (70, 115, 270), "1-2 hours"),
    ("Tile and grout cleaning", "tile-and-grout-cleaning", DEEP, "Floors, showers and kitchen walls scrubbed.", (135, 315, 630), "2-5 hours"),
    ("Car interior cleaning", "car-interior-cleaning", HOUSE, "Seats, carpets, dashboard and doors.", (80, 180, 360), "1-3 hours"),
    ("Water damage cleaning", "water-damage-cleaning", DEEP, "Cleaning and drying after a leak or a flood.", (270, 810, 2700), "1-5 days"),
    ("Kitchen exhaust cleaning", "kitchen-exhaust-cleaning", WORK, "Canopies, filters and grease in commercial kitchens.", (180, 405, 810), "2-5 hours"),
    ("Air conditioner cleaning", "air-conditioner-cleaning", HOUSE, "Filters, covers and vents.", (80, 195, 540), "1-3 hours"),
    ("Aged care cleaning", "aged-care-cleaning", HOUSE, "House cleaning for older people living at home.", (105, 180, 285), "2-3 hours"),
    ("Rug cleaning", "rug-cleaning", HOUSE, "Wool, synthetic and delicate rugs.", (70, 135, 315), "1-2 hours"),
    ("Industrial cleaning", "industrial-cleaning", WORK, "Warehouses, factories and storage areas.", (270, 810, 2250), "3-8 hours"),
]  # fmt: skip


def load(apps, schema_editor):
    CleaningType = apps.get_model("website", "CleaningType")
    services = {row.slug: row for row in apps.get_model("bookings", "Service").objects.all()}
    for order, (name, slug, service, description, prices, time) in enumerate(TYPES, start=1):
        if service not in services:
            continue
        small, average, large = prices or (0, 0, 0)
        CleaningType.objects.create(
            name=name,
            slug=slug,
            service=services[service],
            description=description,
            from_calculator=prices is None or slug == WORK,
            small_price=small,
            average_price=average,
            large_price=large,
            time=time,
            order=order,
        )


class Migration(migrations.Migration):
    dependencies = [("website", "0005_cleaning_types"), ("bookings", "0015_market_prices")]

    operations = [migrations.RunPython(load, migrations.RunPython.noop)]
