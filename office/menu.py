"""The settings pages, with words the owner knows. Shown on the first page of the admin."""

from django.apps import apps
from django.urls import reverse

# Group, then for each page: the model, the title, what you do there, and the icon.
GROUPS = [
    (
        "Bookings and customers",
        [
            ("bookings.booking", "All bookings", "Change, delete or add a booking", "week"),
            ("bookings.customer", "Customers", "Names, phones and emails", "people"),
            ("bookings.emaillog", "Emails", "See what was sent, and send again", "mail"),
        ],
    ),
    (
        "Prices",
        [
            ("bookings.service", "Main services", "Prices in the calculator", "tag"),
            ("website.cleaningtype", "Price guide", "All types of clean and their prices", "list"),
            ("bookings.extra", "Extras", "Oven, windows and other extras", "plus"),
            ("bookings.frequency", "Discounts", "Weekly, fortnightly and monthly", "percent"),
        ],
    ),
    (
        "When and where you work",
        [
            ("bookings.dayoff", "Days off", "Close a day, so nobody can book it", "off"),
            ("bookings.timeslot", "Arrival windows", "The times customers can choose", "clock"),
            ("bookings.suburb", "Suburbs", "Where you clean", "pin"),
        ],
    ),
    (
        "Website",
        [
            ("website.review", "Customer reviews", "Words and stars from real customers", "star"),
            ("website.jobphoto", "Before and after photos", "Photos of your own jobs", "photo"),
            ("website.question", "Questions", "Questions and answers on the website", "help"),
            ("website.promise", "Promises", "The cards about what to expect", "check"),
            ("website.post", "Blog", "Tips and news", "edit"),
        ],
    ),
    (
        "Business",
        [
            ("bookings.businesssettings", "Business settings", "Phone, hours, ABN, fees and number of teams", "gear"),
            ("auth.user", "Logins", "Who can log in, and their passwords", "lock"),
        ],
    ),
]

NOTHING_TO_ADD = {"bookings.businesssettings", "bookings.emaillog"}


def cards_for(user):
    """The groups with only the pages this person may open."""
    groups = []
    for title, pages in GROUPS:
        cards = []
        for label, name, text, icon in pages:
            app, model = label.split(".")
            if user.has_perm(f"{app}.view_{model}"):
                url = reverse(f"admin:{app}_{model}_changelist")
                card = {"title": name, "text": text, "icon": icon, "url": url}
                if label not in NOTHING_TO_ADD:
                    card["count"] = apps.get_model(label).objects.count()
                    if user.has_perm(f"{app}.add_{model}"):
                        # A new booking goes through the office form, which shows the free times.
                        card["add"] = reverse("office_add" if model == "booking" else f"admin:{app}_{model}_add")
                cards.append(card)
        if cards:
            groups.append({"title": title, "cards": cards})
    return groups
