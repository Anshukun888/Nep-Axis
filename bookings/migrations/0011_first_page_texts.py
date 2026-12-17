"""First texts for the service and suburb pages. The owner can change them in the admin.

Postcodes, councils and distances were checked on Wikipedia in December 2026.
"""

from django.db import migrations

# slug: about, what is included, good to know
SERVICES = {
    "end-of-lease-cleaning": (
        "Moving out is easier when the clean is one job you can hand over. We work through the whole home, room by "
        "room, so it is ready for your final inspection.\n\n"
        "Your property manager decides the result of the inspection, so send us their checklist if you have one. "
        "We will tell you before the day if something on it needs an extra or a different price.",
        "Floors in every room\nKitchen\nBathrooms\nMarks on the walls",
        "Empty the home first, so we can reach the floors and cupboards.\n"
        "Keep the power and water on until the clean is finished.\n"
        "The oven, the fridge and the inside of the windows are extras in the calculator.",
    ),
    "house-cleaning": (
        "A regular clean keeps the home under control, so your weekend is not spent on the bathroom. Book once, or "
        "choose weekly, fortnightly or monthly visits for a lower price on each clean.\n\n"
        "Tell us which rooms matter most to you and we will start there.",
        "Dusting\nFloors\nKitchen\nBathrooms",
        "Pick up clothes and toys first, so the time goes into cleaning.\n"
        "Tell us about pets, allergies and surfaces that need care.\n"
        "You do not need to be home if we can get in.",
    ),
    "commercial-cleaning": (
        "For offices and other workplaces. We clean before you open or after you close, so your team and your "
        "customers are not working around us.\n\n"
        "Every site is different, so there is no online price. Message us on WhatsApp and we will work out a quote "
        "with you.",
        "Desks\nFloors\nShared kitchens",
        "Tell us the suburb, the rough size of the site and how often you need us.\n"
        "Say which hours suit you, and how we get in.\n"
        "Photos of the rooms help us quote.",
    ),
    "disinfectant-and-deep-cleaning": (
        "For a kitchen or bathroom that needs more than a regular clean. First we scrub, because disinfectant works "
        "best on a clean surface. Then we wipe disinfectant over the places hands touch most.\n\n"
        "It also makes a good first visit before regular house cleaning.",
        "Full scrub of the kitchen\nFull scrub of the bathroom\nHard-to-reach spots\n"
        "Disinfectant on benches, handles, taps and switches",
        "Tell us about allergies, asthma, babies and pets before the day.\n"
        "Clear the benches, so we can reach all of the surface.\n"
        "Open windows help the rooms dry after the clean.",
    ),
}

# slug: postcode, council, about, tips
SUBURBS = {
    "brunswick": (
        "3056", "City of Merri-bek",
        "Brunswick is about 5 km north of the city, with Sydney Road running through it. RMIT has a campus here and "
        "the University of Melbourne is close, so many homes are shared by students.\n\n"
        "In a shared house, the kitchen and bathroom usually need the most time. If one person is moving out and the "
        "others are staying, tell us which rooms to clean.",
        "Agree with your housemates on the rooms before you book.\n"
        "Sydney Road is busy, so tell us if a side street or rear lane is better for unloading.",
    ),
    "carlton": (
        "3053", "City of Melbourne",
        "Carlton sits right beside the city, about 3 km north of its centre. It is known for Lygon Street, the Carlton "
        "Gardens and its Victorian-era buildings.\n\n"
        "Older terraces often have high ceilings, decorative plaster and timber floors. Tell us about original "
        "surfaces, so we can plan the right products for them.",
        "Point out any plaster, tiles or timber that needs a gentle clean.\n"
        "Tell us if the home has steep stairs or more than one level.",
    ),
    "coburg": (
        "3058", "City of Merri-bek",
        "Coburg is about 8 km north of the city, further up Sydney Road from Brunswick. Most of it is in the City of "
        "Merri-bek, and a few properties on the eastern edge are in the City of Darebin.\n\n"
        "If you are leaving a rental, check which council you are in before you book a hard rubbish collection. "
        "Rubbish left behind can hold up a final inspection.",
        "Have the rubbish taken away before the day of the clean.\n"
        "Count a sunroom or study as a bedroom in the calculator if you want it cleaned.",
    ),
    "docklands": (
        "3008", "City of Melbourne",
        "Docklands is on the Yarra, at the western end of the city centre. It is mostly a waterfront area, and many "
        "homes here are apartments.\n\n"
        "Apartment buildings often have rules for visitors and trades. A little planning about lifts, parking and "
        "entry saves time on the day.",
        "Ask your building manager if we need to sign in or book a lift.\n"
        "Tell us how to get the entry fob, and where a work vehicle can park.\n"
        "The outside of high windows is usually a job for the building, so check with them.",
    ),
    "essendon": (
        "3040", "City of Moonee Valley",
        "Essendon is about 8 km north-west of the city, between Hoffmans Road and the Moonee Ponds Creek.\n\n"
        "If you have a larger family home, a regular clean can cover just the rooms you use most. Choose fewer "
        "bedrooms in the calculator and tell us which ones to skip.",
        "Write down the rooms to skip, so the price matches the work.\n"
        "Tell us if there is a driveway we can use.",
    ),
    "fitzroy": (
        "3065", "City of Yarra",
        "Fitzroy was planned in 1839 as Melbourne's first suburb. It covers only about 100 hectares, so homes are "
        "close together and streets are narrow.\n\n"
        "Parking is the part to plan here. Tell us if you have a visitor permit or a rear lane we can use, so the "
        "team can unload close to your door.",
        "Check the parking signs on your street, and tell us the time limits.\n"
        "Living above a shop? Tell us which door to use.",
    ),
    "footscray": (
        "3011", "City of Maribyrnong",
        "Footscray is about 5 km west of the city, with a busy central shopping area known for its food.\n\n"
        "If you cook at home a lot, oil settles on the splashback, the rangehood and the tops of cupboards. A deep "
        "clean of the kitchen is a good start before regular visits.",
        "Add the oven in the calculator if it has not been cleaned for a while.\n"
        "Tell us about market or event days that make it hard to park near you.",
    ),
    "glen-waverley": (
        "3150", "City of Monash",
        "Glen Waverley is about 19 km south-east of the city, at the end of the Glen Waverley train line.\n\n"
        "In a home with several bathrooms, the bathrooms take more of the time than the bedrooms. Count every shower "
        "room and ensuite in the calculator, so your price is right the first time.",
        "Include the ensuite and the guest bathroom in your count.\n"
        "For more than six bedrooms or four bathrooms, message us for a price.",
    ),
    "hawthorn": (
        "3122", "City of Boroondara",
        "Hawthorn is about 6 km east of the city, across the Yarra from Richmond. Swinburne University is here, so "
        "the suburb has student rentals as well as family homes.\n\n"
        "Many student leases end around the same time of year. If your lease ends with the semester, choose your day "
        "early.",
        "Book as soon as you know your moving date.\n"
        "Ask your agent when the keys are due, then choose a clean that ends before that.",
    ),
    "northcote": (
        "3070", "City of Darebin",
        "Northcote is about 6 km north-east of the city. The Merri Creek runs along its western side, and High Street "
        "goes through the middle.\n\n"
        "If you walk the dog or ride along the creek in winter, mud ends up in the hallway. Tell us about entry "
        "floors and rugs, and we will give them extra attention.",
        "Tell us if your floors are timber, so we bring the right mop and products.\n"
        "Let us know where pets will be during the clean.",
    ),
    "port-melbourne": (
        "3207", "City of Port Phillip",
        "Port Melbourne is about 3 km south-west of the city, on the shore of Hobsons Bay. The homes south of the West "
        "Gate Freeway are in the City of Port Phillip. The area north of it is in the City of Melbourne.\n\n"
        "It has homes near the beach and a large business area around Fishermans Bend, so we can be asked for a house "
        "clean or an office quote.",
        "Near the water, salt can build up on glass. Add inside windows if you see it.\n"
        "For a workplace in Fishermans Bend, ask for a quote on WhatsApp.",
    ),
    "preston": (
        "3072", "City of Darebin",
        "Preston is about 9 km north-east of the city, next to Northcote and Coburg. It is the home of the Preston "
        "Market.\n\n"
        "If you are renovating or moving into an older house, start with a deep clean before the furniture arrives. "
        "It is much easier to reach every corner of an empty room.",
        "Tell us about building dust. It may need more time than the online price allows.\n"
        "Book the clean for the day after the trades finish.",
    ),
    "richmond": (
        "3121", "City of Yarra",
        "Richmond is about 3 km east of the city. Its main shopping strips are Swan Street, Bridge Road and Victoria "
        "Street, and the MCG is close by.\n\n"
        "On big event days, parking and traffic are harder. If your clean is on a match day, an early arrival window "
        "can make things easier.",
        "Check for events at the MCG before you choose a time.\n"
        "Tell us if you live in an apartment and we need a code or a fob.",
    ),
    "south-yarra": (
        "3141", "City of Stonnington",
        "South Yarra is about 4 km south-east of the city, around Toorak Road and Chapel Street. Punt Road divides it: "
        "the eastern side is in the City of Stonnington and the western side is in the City of Melbourne.\n\n"
        "That matters for parking, because each council has its own permits. Tell us which side of Punt Road you "
        "are on.",
        "Tell us about marble, stone benches or other surfaces that need care.\n"
        "Ask your building manager about visitor parking.",
    ),
    "st-kilda": (
        "3182", "City of Port Phillip",
        "St Kilda is by the bay, about 6 km south-east of the city. It is known for its beach, Acland Street, and its "
        "old flats and mansions.\n\n"
        "Living near the beach means sand. It collects in window tracks, skirting boards and shower drains, so point "
        "out those places when we arrive.",
        "Shake out beach rugs and towels before the clean.\n"
        "In an older block of flats, tell us which floor you are on and if there is a lift.",
    ),
    "sunshine": (
        "3020", "City of Brimbank",
        "Sunshine is about 12 km west of the city, with a large train station and a busy town centre. Homes here are a "
        "mix of older period houses and houses built after the war.\n\n"
        "It is also one of the larger work areas outside the city. We quote for workplaces as well as homes.",
        "Tell us the rough age of your home and the type of floors.\n"
        "For an office or a showroom, send photos on WhatsApp for a quote.",
    ),
    "werribee": (
        "3030", "City of Wyndham",
        "Werribee is about 32 km south-west of the city, on the Werribee River and about halfway to Geelong. It is the "
        "furthest suburb on our regular run.\n\n"
        "Because of the distance, it helps to plan everything in one visit. Add the oven, fridge or windows when you "
        "book, and not on the day.",
        "Choose all your extras in the calculator before you book.\n"
        "Choose a second day that also suits you, in case your first choice is full.",
    ),
}

NEARBY = [
    ("brunswick", "coburg"), ("brunswick", "carlton"), ("brunswick", "northcote"), ("brunswick", "essendon"),
    ("carlton", "fitzroy"), ("carlton", "docklands"), ("coburg", "preston"), ("docklands", "port-melbourne"),
    ("docklands", "footscray"), ("essendon", "footscray"), ("fitzroy", "richmond"), ("fitzroy", "northcote"),
    ("footscray", "sunshine"), ("hawthorn", "richmond"), ("hawthorn", "south-yarra"), ("northcote", "preston"),
    ("port-melbourne", "st-kilda"), ("richmond", "south-yarra"), ("south-yarra", "st-kilda"),
]  # fmt: skip


def load(apps, schema_editor):
    Service, Suburb = (apps.get_model("bookings", name) for name in ["Service", "Suburb"])
    for slug, (about, includes, good_to_know) in SERVICES.items():
        Service.objects.filter(slug=slug, about="").update(about=about, includes=includes, good_to_know=good_to_know)
    for slug, (postcode, council, about, tips) in SUBURBS.items():
        Suburb.objects.filter(slug=slug, about="").update(
            postcode=postcode, council=council, about=about, tips=tips
        )
    suburbs = {suburb.slug: suburb for suburb in Suburb.objects.all()}
    for first, second in NEARBY:
        if first in suburbs and second in suburbs:
            # Inside a migration Django does not add the other direction by itself.
            suburbs[first].nearby.add(suburbs[second])
            suburbs[second].nearby.add(suburbs[first])


class Migration(migrations.Migration):
    dependencies = [("bookings", "0010_page_texts")]

    operations = [migrations.RunPython(load, migrations.RunPython.noop)]
