import os

from django.contrib.auth import get_user_model
from django.contrib.auth.models import Group, Permission
from django.contrib.auth.password_validation import validate_password
from django.core.exceptions import ValidationError
from django.core.management.base import BaseCommand, CommandError

# Staff work with bookings. Prices, settings and logins are for the owner.
STAFF_PERMISSIONS = {
    "booking": ["view", "add", "change"],
    "bookingextra": ["view", "add", "change", "delete"],
    "customer": ["view", "add", "change"],
    "dayoff": ["view"],
    "emaillog": ["view", "change"],
}


class Command(BaseCommand):
    help = "Creates the owner and staff logins from ADMIN_* and STAFF_* in .env."

    def add_arguments(self, parser):
        parser.add_argument(
            "--reset-passwords", action="store_true", help="Also set existing logins back to the .env passwords."
        )

    def handle(self, *args, **options):
        group, _ = Group.objects.get_or_create(name="Staff")
        codenames = [f"{action}_{model}" for model, actions in STAFF_PERMISSIONS.items() for action in actions]
        group.permissions.set(
            Permission.objects.filter(content_type__app_label="bookings", codename__in=codenames)
        )
        for prefix in ["ADMIN", "STAFF"]:
            self.create(prefix, group, options["reset_passwords"])

    def create(self, prefix, group, reset):
        username, password = os.getenv(f"{prefix}_USERNAME", ""), os.getenv(f"{prefix}_PASSWORD", "")
        if not username or not password:
            self.stdout.write(f"{prefix}: skipped. Fill in {prefix}_USERNAME and {prefix}_PASSWORD in .env.")
            return
        User = get_user_model()
        user = User.objects.filter(username=username).first()
        if user and not reset:
            self.stdout.write(f"{prefix}: {username} already exists, nothing changed.")
            return
        created = user is None
        user = user or User(username=username, is_staff=True, is_superuser=prefix == "ADMIN")
        try:
            validate_password(password, user)
        except ValidationError as error:
            raise CommandError(f"{prefix}_PASSWORD is too weak: {' '.join(error.messages)}")
        user.set_password(password)
        user.save()
        if created and prefix == "STAFF":
            user.groups.add(group)
        self.stdout.write(f"{prefix}: {username} {'created' if created else 'password reset'}.")
