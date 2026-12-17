from django.core.management.base import BaseCommand, CommandError
from django.utils import timezone

from bookings.emails import owner_address, send_emails, waiting_bookings
from bookings.models import BusinessSettings, EmailLog


class Command(BaseCommand):
    help = "Emails the owner about bookings nobody has answered for 24 hours. Sends at most once a day."

    def handle(self, *args, **options):
        today = timezone.localdate()
        if BusinessSettings.load().last_reminder_on == today:
            self.stdout.write("Today's reminder was already sent.")
            return
        count = waiting_bookings().count()
        if not count:
            self.stdout.write("No bookings are waiting.")
            return
        recipient = owner_address()
        if not recipient:
            raise CommandError("Add an alert email in Business settings first.")
        log = EmailLog.objects.create(kind=EmailLog.Kind.REMINDER, recipient=recipient)
        send_emails([log.pk])
        log.refresh_from_db()
        if log.status != EmailLog.Status.SENT:
            raise CommandError("The reminder was not sent. See Emails in the admin.")
        BusinessSettings.objects.update(last_reminder_on=today)
        self.stdout.write(f"Reminder sent. Bookings waiting: {count}.")
