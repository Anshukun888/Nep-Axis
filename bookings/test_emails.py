from datetime import timedelta
from io import StringIO
from unittest.mock import patch

from django.contrib.auth import get_user_model
from django.core import mail
from django.core.mail.backends.locmem import EmailBackend
from django.core.management import CommandError, call_command
from django.test import override_settings
from django.urls import reverse
from django.utils import timezone

from .emails import KIND_FOR_STATUS, queue_status_email, send_emails
from .models import Booking, BusinessSettings, Customer, EmailLog, Service
from .test_booking import HOUSE, BookingTestCase

Status, Kind = Booking.Status, EmailLog.Kind


class NoConnection(EmailBackend):
    def open(self):
        raise ConnectionRefusedError("no internet")


class NoSending(EmailBackend):
    def send_messages(self, messages):
        raise OSError("refused test@example.com")


BROKEN = override_settings(EMAIL_BACKEND="bookings.test_emails.NoConnection")


@override_settings(EMAIL_HOST_USER="", SITE_URL="https://site.example")
class EmailTestCase(BookingTestCase):
    def setUp(self):
        super().setUp()
        self.change_settings(alert_email="owner@example.com")

    def send_form(self, **changes):
        with self.captureOnCommitCallbacks(execute=True):
            response = self.send(**changes)
        self.assertEqual(response.status_code, 302)
        return Booking.objects.order_by("pk").last()

    def sent_to(self, address):
        return [message for message in mail.outbox if message.to == [address]]


class PublicBookingEmailTests(EmailTestCase):
    def test_customer_and_owner_get_one_email_each(self):
        booking = self.send_form()
        self.assertEqual(len(mail.outbox), 2)
        customer, owner = self.sent_to("test@example.com")[0], self.sent_to("owner@example.com")[0]
        html = customer.alternatives[0].content
        for text in [booking.number, "House cleaning", "Newtown", "7 am to 10 am", "$135"]:
            with self.subTest(text=text):
                self.assertIn(text, customer.body)
                self.assertIn(text, html)
        self.assertIn(f"https://site.example{booking.get_absolute_url()}", customer.body)
        self.assertIn(booking.number, owner.subject)
        self.assertIn("0400 000 000", owner.body)
        self.assertIn(f"https://site.example/office/booking/{booking.pk}/", owner.body)
        self.assertEqual(set(EmailLog.objects.values_list("status", flat=True)), {"sent"})

    def test_auto_confirmed_booking_gets_one_confirmed_email(self):
        self.change_settings(auto_confirm=True)
        self.send_form()
        (message,) = self.sent_to("test@example.com")
        self.assertIn("is confirmed", message.subject)
        self.assertNotIn("waiting", self.sent_to("owner@example.com")[0].subject)

    def test_emails_wait_for_the_save(self):
        with self.captureOnCommitCallbacks() as callbacks:
            self.send()
        self.assertEqual(len(mail.outbox), 0)
        self.assertEqual(len(callbacks), 2)

    def test_refused_booking_sends_nothing(self):
        with self.captureOnCommitCallbacks(execute=True):
            self.send(phone="1")
        self.assertEqual(len(mail.outbox), 0)

    def test_email_never_shows_the_saved_customer(self):
        Customer.objects.create(name="Saved Name", phone="0400 000 000", email="saved@example.com")
        self.send_form(name="Typed Name")
        self.assertEqual(self.sent_to("saved@example.com"), [])
        (message,) = self.sent_to("test@example.com")
        for text in ["Saved Name", "saved@example.com", "xisting"]:
            self.assertNotIn(text, message.body + message.alternatives[0].content)

    def test_typed_html_is_escaped(self):
        self.send_form(name="<b>Nobody</b>")  # A suburb with < is refused, so the name carries it.
        pages = [message.alternatives[0].content for message in mail.outbox]
        self.assertTrue(pages)
        self.assertTrue(any("&lt;b&gt;Nobody" in page for page in pages))
        self.assertFalse(any("<b>Nobody" in page for page in pages))

    def test_owner_address_falls_back_to_the_gmail_account(self):
        self.change_settings(alert_email="")
        with override_settings(EMAIL_HOST_USER="gmail@example.com"):
            self.send_form()
        self.assertEqual(len(self.sent_to("gmail@example.com")), 1)


class FailureTests(EmailTestCase):
    def test_booking_is_saved_when_emails_fail(self):
        for backend in ["NoConnection", "NoSending"]:
            with (
                self.subTest(backend=backend),
                override_settings(EMAIL_BACKEND=f"bookings.test_emails.{backend}"),
                self.assertLogs("bookings.emails", "ERROR") as logs,
            ):
                booking = self.send_form()
                self.assertEqual([log.status for log in booking.emails.all()], ["failed", "failed"])
                self.assertTrue(booking.emails.first().error)
                self.assertNotIn("test@example.com", "".join(logs.output))

    def test_staff_see_the_failure_and_can_send_again(self):
        with BROKEN, self.assertLogs("bookings.emails", "ERROR"):
            booking = self.send_form()
        self.client.force_login(get_user_model().objects.create_superuser("owner", password="test-only"))
        bookings_url = reverse("admin:bookings_booking_changelist")
        self.assertContains(self.client.get(bookings_url), "Emails that were not sent: 2")

        Booking.objects.update(contact_email="corrected@example.com")
        url = reverse("admin:bookings_emaillog_changelist")
        data = {"action": "send_again", "_selected_action": [log.pk for log in booking.emails.all()]}
        self.client.post(url, data)
        self.client.post(url, data)
        self.assertEqual(len(mail.outbox), 2)
        self.assertEqual(len(self.sent_to("corrected@example.com")), 1)
        self.assertNotContains(self.client.get(bookings_url), "Emails that were not sent")

    def test_outdated_email_is_not_sent_again(self):
        with BROKEN, self.assertLogs("bookings.emails", "ERROR"):
            booking = self.send_form()
        Booking.objects.update(status=Status.CANCELLED)
        self.client.force_login(get_user_model().objects.create_superuser("owner", password="test-only"))
        pk = booking.emails.get(kind=Kind.RECEIVED).pk
        data = {"action": "send_again", "_selected_action": [pk]}
        page = self.client.post(reverse("admin:bookings_emaillog_changelist"), data, follow=True)
        self.assertContains(page, "Skipped 1")
        self.assertEqual(len(mail.outbox), 0)

    def test_an_email_is_never_sent_twice(self):
        log = EmailLog.objects.create(booking=self.add_booking(), kind=Kind.RECEIVED, recipient="a@example.com")
        EmailLog.objects.update(claimed_at=timezone.now())  # Another process is sending it now.
        send_emails([log.pk])
        self.assertEqual(len(mail.outbox), 0)
        EmailLog.objects.update(claimed_at=timezone.now() - timedelta(minutes=5))  # That process stopped.
        send_emails([log.pk])
        send_emails([log.pk])
        self.assertEqual(len(mail.outbox), 1)


class AdminEmailTests(EmailTestCase):
    def setUp(self):
        super().setUp()
        self.client.force_login(get_user_model().objects.create_superuser("owner", password="test-only"))
        self.customer = Customer.objects.create(name="Test Person", phone="0400 000 000", email="test@example.com")

    def save(self, booking=None, **changes):
        data = {
            "status": "new",
            "customer": self.customer.pk,
            "service": Service.objects.get(slug=HOUSE).pk,
            "bedrooms": 2,
            "bathrooms": 1,
            "date": self.day.isoformat(),
            "slot": self.slots[0].pk,
            "suburb": "Newtown",
            "total": "",
            "bookingextra_set-TOTAL_FORMS": 0,
            "bookingextra_set-INITIAL_FORMS": 0,
        }
        name, args = ("change", [booking.pk]) if booking else ("add", [])
        with self.captureOnCommitCallbacks(execute=True):
            response = self.client.post(reverse(f"admin:bookings_booking_{name}", args=args), data | changes)
        self.assertEqual(response.status_code, 302)
        return Booking.objects.order_by("pk").last()

    def test_each_status_change_emails_the_customer_once(self):
        booking = self.save()
        self.assertIn("booking request", mail.outbox[0].subject)
        self.assertIn("$135", mail.outbox[0].body)
        for status, words in [("confirmed", "confirmed"), ("cancelled", "cancelled"), ("declined", "cannot take")]:
            with self.subTest(status=status):
                mail.outbox.clear()
                self.save(booking, status=status)
                self.save(booking, status=status, suburb="Marrickville")
                (message,) = mail.outbox
                self.assertIn(words, message.subject)
                self.assertEqual(message.to, ["test@example.com"])

    def test_done_sends_nothing(self):
        booking = self.save()
        mail.outbox.clear()
        with self.assertRaises(AssertionError):
            self.save(booking, status="done")  # The job is still to come.
        Booking.objects.update(date=timezone.localdate())
        self.save(booking, status="done", date=timezone.localdate().isoformat())
        booking.refresh_from_db()
        self.assertEqual(booking.status, "done")
        self.assertEqual(mail.outbox, [])

    def test_customer_without_email_is_skipped_and_staff_are_told(self):
        Customer.objects.update(email="")
        self.save()
        self.assertEqual(mail.outbox, [])
        page = self.client.get(reverse("admin:bookings_booking_changelist"))
        self.assertContains(page, "has no email address")

    def test_list_actions_email_the_customer_once(self):
        for action, words in [("confirm_bookings", "confirmed"), ("decline_bookings", "cannot take")]:
            with self.subTest(action=action):
                booking = self.save()
                mail.outbox.clear()
                data = {"action": action, "_selected_action": [booking.pk]}
                for _ in range(2):
                    with self.captureOnCommitCallbacks(execute=True):
                        self.client.post(reverse("admin:bookings_booking_changelist"), data)
                (message,) = mail.outbox
                self.assertIn(words, message.subject)

    def test_email_pages_open(self):
        booking = self.save()
        log = booking.emails.get()
        for url in [
            reverse("admin:bookings_emaillog_changelist"),
            reverse("admin:bookings_emaillog_change", args=[log.pk]),
            reverse("admin:bookings_booking_change", args=[booking.pk]),
        ]:
            self.assertContains(self.client.get(url), "test@example.com")


class ReminderTests(EmailTestCase):
    def remind(self):
        out = StringIO()
        call_command("send_reminders", stdout=out)
        return out.getvalue()

    def make_old(self, booking, hours=25):
        Booking.objects.filter(pk=booking.pk).update(created_at=timezone.now() - timedelta(hours=hours))

    def test_owner_is_reminded_once_a_day(self):
        old, fresh, answered = self.add_booking(status="new"), self.add_booking(status="new", slot=1), self.add_booking(status="new", slot=2)
        self.make_old(old)
        self.make_old(fresh, hours=23)
        self.make_old(answered)
        Booking.objects.filter(pk=answered.pk).update(status=Status.CONFIRMED)
        self.assertIn("Bookings waiting: 1", self.remind())
        self.assertIn("already sent", self.remind())
        (message,) = self.sent_to("owner@example.com")
        self.assertIn(old.number, message.body)
        self.assertNotIn(fresh.number, message.body)
        self.assertNotIn(answered.number, message.body)

        yesterday = timezone.localdate() - timedelta(days=1)
        BusinessSettings.objects.update(last_reminder_on=yesterday)
        self.remind()
        self.assertEqual(len(mail.outbox), 2)

    def test_nothing_is_sent_when_nothing_waits(self):
        self.add_booking(status="new")
        self.assertIn("No bookings", self.remind())
        self.assertEqual(mail.outbox, [])

    def test_failed_reminder_is_tried_again(self):
        self.make_old(self.add_booking(status="new"))
        with BROKEN, self.assertLogs("bookings.emails", "ERROR"), self.assertRaises(CommandError):
            self.remind()
        self.assertIn("Reminder sent", self.remind())


class KindTests(EmailTestCase):
    def test_every_customer_email_has_text_and_html(self):
        booking = self.add_booking(status="new")
        Booking.objects.update(contact_email="test@example.com")
        for status in KIND_FOR_STATUS:
            with self.subTest(status=status):
                mail.outbox.clear()
                booking.refresh_from_db()
                booking.status = status
                with self.captureOnCommitCallbacks(execute=True):
                    queue_status_email(booking)
                self.assertIn(booking.number, mail.outbox[0].body)
                self.assertEqual(mail.outbox[0].alternatives[0].mimetype, "text/html")


class LoginCommandTests(BookingTestCase):
    ENV = {
        "ADMIN_USERNAME": "boss",
        "ADMIN_PASSWORD": "a-Long-test-pass-1",
        "STAFF_USERNAME": "helper",
        "STAFF_PASSWORD": "a-Long-test-pass-2",
    }

    def run_command(self, *args, **env):
        out = StringIO()
        with patch.dict("os.environ", self.ENV | env):
            call_command("create_logins", *args, stdout=out)
        return out.getvalue()

    def test_owner_and_staff_can_do_the_right_things(self):
        output = self.run_command()
        self.assertNotIn("a-Long-test-pass", output)
        booking = self.add_booking(status="new")

        def code(name, *args):
            return self.client.get(reverse(f"admin:{name}", args=args)).status_code

        self.assertTrue(self.client.login(username="helper", password="a-Long-test-pass-2"))
        self.assertEqual(code("bookings_booking_change", booking.pk), 200)
        self.assertEqual(code("bookings_booking_add"), 200)
        for name in ["bookings_service_changelist", "auth_user_changelist"]:
            self.assertEqual(code(name), 403)
        self.assertEqual(code("bookings_businesssettings_change", 1), 403)

        self.assertTrue(self.client.login(username="boss", password="a-Long-test-pass-1"))
        self.assertEqual(code("auth_user_changelist"), 200)

    def test_running_it_again_keeps_passwords_unless_asked(self):
        self.run_command()
        self.run_command(ADMIN_PASSWORD="a-New-test-pass-3")
        self.assertTrue(self.client.login(username="boss", password="a-Long-test-pass-1"))
        self.run_command("--reset-passwords", ADMIN_PASSWORD="a-New-test-pass-3")
        self.assertTrue(self.client.login(username="boss", password="a-New-test-pass-3"))

    def test_weak_and_empty_passwords_make_no_login(self):
        with self.assertRaises(CommandError):
            self.run_command(ADMIN_PASSWORD="12345678")
        self.assertIn("skipped", self.run_command(ADMIN_PASSWORD="", STAFF_PASSWORD=""))
        self.assertFalse(get_user_model().objects.exists())
