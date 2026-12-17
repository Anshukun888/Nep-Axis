from django.db import migrations

# The business works in Sydney. These were the sample suburbs before.
OLD = [
    "brunswick", "carlton", "coburg", "docklands", "essendon", "fitzroy", "footscray", "glen-waverley", "hawthorn",
    "northcote", "port-melbourne", "preston", "richmond", "south-yarra", "st-kilda", "sunshine", "werribee",
]  # fmt: skip

# Name, postcode, council, latitude, longitude, text, tips
NEW = [
    (
        "Auburn", "2144", "Cumberland City Council", -33.849, 151.033,
        "Auburn is about 16 km west of the city. Its busy main streets are known for their food shops and "
        "restaurants.\n\n"
        "If you cook at home a lot, oil settles on the splashback, the rangehood and the tops of cupboards. A deep "
        "clean of the kitchen is a good start before regular visits.",
        "Tell us if the oven has not been cleaned for a while.\n"
        "Let us know about shopping hours that make it hard to park near you.",
    ),
    (
        "Bankstown", "2200", "City of Canterbury Bankstown", -33.918, 151.035,
        "Bankstown is about 19 km south-west of the city, with a large shopping area around the station.\n\n"
        "For a shop or an office in the centre, the best time is often before you open. Tell us your opening hours, "
        "and we will quote for a time that suits you.",
        "For an office or a shop, send photos on WhatsApp for a quote.\n"
        "Tell us if there is a loading zone or a rear door we can use.",
    ),
    (
        "Blacktown", "2148", "Blacktown City Council", -33.769, 150.906,
        "Blacktown is about 34 km west of the city. It is the furthest suburb on our regular run.\n\n"
        "Because of the distance, it helps to plan everything in one visit. If you want the oven, fridge or windows "
        "done too, tell us before the day.",
        "Message us about any extras as soon as you book.\n"
        "Choose a second day that also suits you, in case your first choice is full.",
    ),
    (
        "Bondi", "2026", "Waverley Council", -33.893, 151.263,
        "Bondi is about 7 km east of the city, next to the famous beach.\n\n"
        "Living near the beach means sand. It collects in window tracks, skirting boards and shower drains, so point "
        "out those places when we arrive.",
        "Shake out beach rugs and towels before the clean.\n"
        "On warm weekends parking fills up early, so a morning window is easier.",
    ),
    (
        "Burwood", "2134", "Burwood Council", -33.877, 151.104,
        "Burwood is in the Inner West, about 12 km from the city. It has apartment towers near the station and older "
        "Federation homes in the streets around them.\n\n"
        "Older homes often have high ceilings, decorative plaster and timber floors. Tell us about original surfaces, "
        "so we can plan the right products for them.",
        "Point out any plaster, tiles or timber that needs a gentle clean.\n"
        "In a tower, tell us which lift and entrance to use.",
    ),
    (
        "Chatswood", "2067", "City of Willoughby", -33.797, 151.183,
        "Chatswood is on the Lower North Shore, about 10 km north of the city. It is a large centre for shops and "
        "offices, with many apartments close to the station.\n\n"
        "Apartment buildings often have rules for visitors and trades. A little planning about lifts, parking and "
        "entry saves time on the day.",
        "Ask your building manager if we need to sign in or book a lift.\n"
        "The outside of high windows is usually a job for the building, so check with your strata manager.",
    ),
    (
        "Hurstville", "2220", "Georges River Council", -33.967, 151.102,
        "Hurstville is about 16 km south of the city, in the St George area.\n\n"
        "In a home with several bathrooms, the bathrooms take more of the time than the bedrooms. Count every shower "
        "room and ensuite in the calculator, so your price is right the first time.",
        "Include the ensuite and the guest bathroom in your count.\n"
        "For more than six bedrooms or four bathrooms, message us for a price.",
    ),
    (
        "Liverpool", "2170", "Liverpool City Council", -33.920, 150.923,
        "Liverpool is in south-west Sydney, on the western bank of the Georges River.\n\n"
        "If you have a larger family home, a regular clean can cover just the rooms you use most. Choose fewer "
        "bedrooms in the calculator and tell us which ones to skip.",
        "Write down the rooms to skip, so the price matches the work.\n"
        "Tell us if there is a driveway we can use.",
    ),
    (
        "Manly", "2095", "Northern Beaches Council", -33.797, 151.285,
        "Manly is about 17 km north-east of the city, between the harbour and the ocean, with a ferry to Circular "
        "Quay.\n\n"
        "Salt in the air leaves a film on glass and balcony doors. Regular cleaning keeps it from building up.",
        "Ask us about inside windows if you see salt on the glass.\n"
        "Tell us the time limits on the parking signs near your home.",
    ),
    (
        "Marrickville", "2204", "Inner West Council", -33.911, 151.155,
        "Marrickville is about 7 km south-west of the city, on the northern bank of the Cooks River. Homes, shops and "
        "small industrial areas sit close together here.\n\n"
        "If you are renovating or moving into an older house, start with a deep clean before the furniture arrives. "
        "It is much easier to reach every corner of an empty room.",
        "Tell us about building dust. It may need more time than the online price allows.\n"
        "Book the clean for the day after the trades finish.",
    ),
    (
        "Newtown", "2042", "City of Sydney and Inner West Council", -33.898, 151.179,
        "Newtown is about 4 km south-west of the city, along King Street and close to the University of Sydney.\n\n"
        "In a shared house, the kitchen and bathroom usually need the most time. If one person is moving out and the "
        "others are staying, tell us which rooms to clean.",
        "Agree with your housemates on the rooms before you book.\n"
        "King Street is busy, so tell us if a side street or rear lane is better for unloading.",
    ),
    (
        "Parramatta", "2150", "City of Parramatta", -33.815, 151.003,
        "Parramatta is about 24 km west of the city, on the Parramatta River. It is often called Sydney's second "
        "city centre, with many offices and apartments.\n\n"
        "We quote for workplaces here as well as homes. Tell us the size of the space and how often you need a clean.",
        "On event days at the stadium, an early arrival window can make things easier.\n"
        "Tell us how to get the entry fob, and where a work vehicle can park.",
    ),
    (
        "Randwick", "2031", "Randwick City Council", -33.914, 151.241,
        "Randwick is about 6 km south-east of the city. The racecourse and the main campus of UNSW are close by, so "
        "the area has student rentals as well as family homes.\n\n"
        "Many student leases end around the same time of year. If your lease ends with the university term, choose "
        "your day early.",
        "Book as soon as you know your moving date.\n"
        "Ask your agent when the keys are due, then choose a clean that ends before that.",
    ),
    (
        "Rockdale", "2216", "Bayside Council", -33.953, 151.137,
        "Rockdale is in southern Sydney, close to the airport and Botany Bay, with the Princes Highway running "
        "through it.\n\n"
        "Near a main road, fine dust settles on window sills, blinds and balcony doors. Tell us if you want extra "
        "time for these places.",
        "Wipe-down of blinds takes time, so message us about it before the day.\n"
        "In an older block of flats, tell us which floor you are on and if there is a lift.",
    ),
    (
        "Ryde", "2112", "City of Ryde", -33.815, 151.101,
        "Ryde is about 13 km north-west of the city, on the north side of the Parramatta River.\n\n"
        "If you walk the dog or play sport on wet days, mud ends up in the hallway. Tell us about entry floors and "
        "rugs, and we will give them extra attention.",
        "Tell us if your floors are timber, so we bring the right mop and products.\n"
        "Let us know where pets will be during the clean.",
    ),
    (
        "Strathfield", "2135", "Strathfield Council", -33.873, 151.094,
        "Strathfield is in the Inner West, around a large train station. Most of it is in the Strathfield Council "
        "area, and small parts belong to Burwood and Canada Bay.\n\n"
        "If you are leaving a rental, check which council you are in before you book a rubbish collection. Rubbish "
        "must be gone before we can clean the garage or the balcony.",
        "Have the rubbish taken away before the day of the clean.\n"
        "Count a sunroom or study as a bedroom in the calculator if you want it cleaned.",
    ),
    (
        "Surry Hills", "2010", "City of Sydney", -33.886, 151.211,
        "Surry Hills is right beside the city centre, with Crown Street running through it. Many homes are terraces "
        "on narrow streets.\n\n"
        "Parking is the part to plan here. Tell us if you have a visitor permit or a rear lane we can use, so the "
        "team can unload close to your door.",
        "Tell us if the home has steep stairs or more than one level.\n"
        "Living above a shop? Tell us which door to use.",
    ),
]  # fmt: skip

NEARBY = [
    ("auburn", "bankstown"), ("auburn", "parramatta"), ("auburn", "strathfield"), ("bankstown", "hurstville"),
    ("bankstown", "liverpool"), ("blacktown", "parramatta"), ("bondi", "randwick"), ("bondi", "surry-hills"),
    ("burwood", "marrickville"), ("burwood", "strathfield"), ("chatswood", "manly"), ("chatswood", "ryde"),
    ("hurstville", "rockdale"), ("marrickville", "newtown"), ("marrickville", "rockdale"),
    ("newtown", "surry-hills"), ("parramatta", "ryde"), ("randwick", "surry-hills"),
]  # fmt: skip


def move_to_sydney(apps, schema_editor):
    """Bookings keep the suburb as text, so nothing else points to the old rows."""
    Suburb = apps.get_model("bookings", "Suburb")
    Suburb.objects.filter(slug__in=OLD).delete()
    made = {}
    for name, postcode, council, latitude, longitude, about, tips in NEW:
        slug = name.lower().replace(" ", "-")
        values = {
            "name": name, "postcode": postcode, "council": council, "latitude": latitude, "longitude": longitude,
            "about": about, "tips": tips,
        }  # fmt: skip
        made[slug] = Suburb.objects.get_or_create(slug=slug, defaults=values)[0]
    for one, two in NEARBY:
        # Old models in a migration do not add the way back by themselves
        made[one].nearby.add(made[two])
        made[two].nearby.add(made[one])


class Migration(migrations.Migration):
    dependencies = [("bookings", "0024_one_confirmed_booking")]
    operations = [migrations.RunPython(move_to_sydney, migrations.RunPython.noop)]
