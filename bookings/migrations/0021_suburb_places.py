from django.db import migrations

# The middle of each suburb, not an address.
PLACES = {
    "brunswick": (-37.767, 144.960),
    "carlton": (-37.800, 144.966),
    "coburg": (-37.744, 144.964),
    "docklands": (-37.815, 144.944),
    "essendon": (-37.752, 144.917),
    "fitzroy": (-37.799, 144.979),
    "footscray": (-37.800, 144.899),
    "glen-waverley": (-37.878, 145.165),
    "hawthorn": (-37.822, 145.035),
    "northcote": (-37.770, 144.998),
    "port-melbourne": (-37.838, 144.930),
    "preston": (-37.742, 145.010),
    "richmond": (-37.820, 144.998),
    "south-yarra": (-37.838, 144.992),
    "st-kilda": (-37.866, 144.981),
    "sunshine": (-37.788, 144.833),
    "werribee": (-37.900, 144.662),
}


def load(apps, schema_editor):
    suburbs = apps.get_model("bookings", "Suburb").objects
    for slug, (latitude, longitude) in PLACES.items():
        suburbs.filter(slug=slug, latitude=None).update(latitude=str(latitude), longitude=str(longitude))


class Migration(migrations.Migration):
    dependencies = [("bookings", "0020_suburb_place")]

    operations = [migrations.RunPython(load, migrations.RunPython.noop)]
