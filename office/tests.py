from datetime import timedelta
from decimal import Decimal
from unittest.mock import patch

from django.contrib.auth import get_user_model
from django.contrib.auth.models import Permission
from django.core import mail
from django.test import override_settings
from django.urls import reverse
from django.utils import timezone

from bookings.models import Booking, Customer, DayOff, Extra
from bookings.test_booking import HOUSE, LEASE, BookingTestCase
from bookings.test_emails import BROKEN

from .stats import chart_data

Status = Booking.Status


@override_settings(EMAIL_HOST_USER="")
class OfficeTestCase(BookingTestCase):
    @classmethod
    def setUpTestData(cls):
        User = get_user_model()
        cls.owner = User.objects.create_superuser("owner", password="test-only")
        cls.staff = User.objects.create_user("helper", password="test-only", is_staff=True)
        names = ["view_booking", "add_booking", "change_booking"]
        cls.staff.user_permissions.set(Permission.objects.filter(codename__in=names))

    def setUp(self):
        super().setUp()
        self.today = timezone.localdate()
        self.client.force_login(self.owner)

    def make(self, status=Status.NEW, day=None, phone="0400 000 000", slot=0, slug=HOUSE, total=None, created=None):
        customer = Customer.objects.filter(phone=phone).first() or Customer.objects.create(
            name=f"Person {phone[-3:]}", phone=phone, email="person@example.com"
        )
        booking = Booking.objects.create(
            customer=customer,
            service=self.service(slug),
            suburb="Richmond",
            date=day or self.day,
            slot=self.slots[slot],
            status=status,
            total=total,
        )
        if created:
            Booking.objects.filter(pk=booking.pk).update(created_at=created)
        return booking

    def change(self, booking, status, **data):
        with self.captureOnCommitCallbacks(execute=True):
            response = self.client.post(reverse("office_status", args=[booking.pk, status]), data, follow=True)
        booking.refresh_from_db()
        return response


class AccessTests(OfficeTestCase):
    def pages(self):
        pk = self.make().pk
        return [
            reverse("office_home"),
            reverse("office_add"),
            reverse("office_charts"),
            reverse("office_booking", args=[pk]),
            reverse("office_status", args=[pk, "declined"]),
        ]

    def test_visitors_and_customers_are_sent_to_the_login(self):
        pages = self.pages()
        visitor = get_user_model().objects.create_user("visitor", password="test-only")
        for login in [None, visitor]:
            self.client.logout()
            if login:
                self.client.force_login(login)
            for url in pages:
                for send in [self.client.get, self.client.post]:
                    with self.subTest(url=url, login=login, method=send.__name__):
                        self.assertIn(send(url).status_code, [302, 405])
                        if send(url).status_code == 302:
                            self.assertIn(reverse("office_login"), send(url).url)
        self.assertEqual(Booking.objects.get().status, Status.NEW)

    def test_income_and_charts_are_for_the_owner_only(self):
        self.client.force_login(self.staff)
        self.assertEqual(self.client.get(reverse("office_charts")).status_code, 403)
        self.assertNotContains(self.client.get(reverse("office_home")), reverse("office_charts"))
        self.client.force_login(self.owner)
        self.assertEqual(self.client.get(reverse("office_charts")).status_code, 200)

    def test_staff_without_permission_cannot_look_or_change(self):
        booking = self.make()
        self.staff.user_permissions.set(Permission.objects.filter(codename="view_booking"))
        self.client.force_login(self.staff)
        url = reverse("office_booking", args=[booking.pk])
        self.assertEqual(self.client.get(url).status_code, 200)
        self.assertEqual(self.client.post(url, {"staff_notes": "x"}).status_code, 403)
        self.assertEqual(self.change(booking, "confirmed").status_code, 403)
        self.assertEqual(self.client.get(reverse("office_add")).status_code, 403)
        self.staff.user_permissions.clear()
        self.assertEqual(self.client.get(reverse("office_home")).status_code, 403)

    def test_login_is_for_staff_and_leads_to_the_jobs(self):
        get_user_model().objects.create_user("visitor", password="test-only")
        self.client.logout()
        url = reverse("office_login")
        self.assertEqual(self.client.post(url, {"username": "visitor", "password": "test-only"}).status_code, 200)
        response = self.client.post(url, {"username": "helper", "password": "test-only"})
        self.assertRedirects(response, reverse("office_home"))
        self.assertRedirects(self.client.post(reverse("office_logout")), url)

    def test_pages_are_not_kept_by_the_browser(self):
        self.assertIn("no-store", self.client.get(reverse("office_home"))["Cache-Control"])


class JobListTests(OfficeTestCase):
    def test_bookings_are_in_the_right_lists(self):
        days = {name: self.today + timedelta(days=n) for name, n in [("past", -2), ("soon", 7), ("later", 8)]}
        expected = {
            "Waiting for your answer": self.make(),
            "Today": self.make(Status.CONFIRMED, self.today),
            "Next 7 days": self.make(Status.CONFIRMED, days["soon"]),
            "Past jobs to mark as done": self.make(Status.CONFIRMED, days["past"]),
        }
        self.make(Status.CONFIRMED, days["later"])
        self.make(Status.CANCELLED, self.today)
        self.make(Status.DONE, days["past"])
        sections = self.client.get(reverse("office_home")).context["sections"]
        self.assertEqual({s["title"]: s["bookings"] for s in sections}, {k: [v] for k, v in expected.items()})

    def test_empty_office_opens(self):
        self.assertContains(self.client.get(reverse("office_home")), "Nothing is waiting")


class StatusTests(OfficeTestCase):
    def test_each_button_changes_the_booking_and_emails_the_customer(self):
        for before, after, words in [
            (Status.NEW, Status.CONFIRMED, "is confirmed"),
            (Status.NEW, Status.DECLINED, "cannot take"),
            (Status.NEW, Status.CANCELLED, "is cancelled"),
            (Status.CONFIRMED, Status.CANCELLED, "is cancelled"),
        ]:
            with self.subTest(before=before, after=after):
                mail.outbox.clear()
                booking = self.make(before)
                self.change(booking, after)
                self.assertEqual(booking.status, after)
                self.assertEqual(len(mail.outbox), 1)
                self.assertIn(words, mail.outbox[0].subject)
                self.change(booking, after)  # A second tap does nothing.
                self.assertEqual(len(mail.outbox), 1)

    def test_done_only_from_the_day_and_without_an_email(self):
        future = self.make(Status.CONFIRMED, self.today + timedelta(days=1))
        self.change(future, Status.DONE)
        self.assertEqual(future.status, Status.CONFIRMED)
        today = self.make(Status.CONFIRMED, self.today)
        self.change(today, Status.DONE)
        self.assertEqual(today.status, Status.DONE)
        self.assertEqual(mail.outbox, [])

    def test_wrong_steps_are_refused(self):
        for before, after in [("declined", "confirmed"), ("done", "cancelled"), ("new", "done"), ("new", "new")]:
            with self.subTest(before=before, after=after):
                booking = self.make(before, self.today)
                self.change(booking, after)
                self.assertEqual(booking.status, before)

    def test_decline_and_cancel_ask_first(self):
        booking = self.make()
        for status, question in [("declined", "Decline this booking?"), ("cancelled", "Cancel this booking?")]:
            page = self.client.get(reverse("office_status", args=[booking.pk, status]))
            self.assertContains(page, question)
        self.client.get(reverse("office_status", args=[booking.pk, "confirmed"]))
        booking.refresh_from_db()
        self.assertEqual(booking.status, Status.NEW)  # Opening a link changes nothing.

    def test_staff_are_told_if_the_email_was_sent(self):
        # Tests hold emails back until the end, so send them at once here, as the real site does.
        with patch("bookings.emails.transaction.on_commit", lambda send, robust: send()):
            self.assertContains(self.change(self.make(), "confirmed"), "An email was sent to person@example.com")
            with BROKEN, self.assertLogs("bookings.emails", "ERROR"):
                self.assertContains(self.change(self.make(), "confirmed"), "Please call them")

    def test_staff_are_told_when_there_is_no_email_address(self):
        booking = self.make()
        Customer.objects.update(email="")
        self.assertContains(self.change(booking, "confirmed"), "no email address")


class BookingPageTests(OfficeTestCase):
    def test_history_label_and_whatsapp(self):
        first, second = self.make(), self.make(Status.DONE, self.today)
        page = self.client.get(reverse("office_booking", args=[first.pk]))
        self.assertContains(page, "New customer")
        self.assertContains(page, second.number)
        self.assertContains(page, "https://wa.me/61400000000?text=Hi%2C%20this%20is%20Nep-Axis")
        self.assertContains(self.client.get(reverse("office_booking", args=[second.pk])), "Existing customer")

    def test_address_and_notes_are_saved(self):
        booking = self.make()
        data = {"street_address": "1 Example St", "staff_notes": "Key in the box", "status": "done"}
        self.client.post(reverse("office_booking", args=[booking.pk]), data)
        booking.refresh_from_db()
        self.assertEqual((booking.street_address, booking.staff_notes), ("1 Example St", "Key in the box"))
        self.assertEqual(booking.status, Status.NEW)

    def test_typed_text_is_escaped(self):
        booking = self.make()
        Customer.objects.update(name="<script>alert(1)</script>")
        for url in [reverse("office_home"), reverse("office_booking", args=[booking.pk])]:
            self.assertNotContains(self.client.get(url), "<script>alert(1)")


class PhoneBookingTests(OfficeTestCase):
    def add(self, **changes):
        data = {
            "name": "Phone Person",
            "phone": "0400 333 333",
            "email": "",
            "service": HOUSE,
            "bedrooms": 2,
            "bathrooms": 1,
            "extras": [Extra.objects.get(name="Oven").pk],
            "date": self.day.isoformat(),
            "slot": self.slots[0].pk,
            "suburb": "Richmond",
            "street_address": "1 Example St",
            "total": "",
            "staff_notes": "Called on Monday",
            "confirmed": "on",
        }
        with self.captureOnCommitCallbacks(execute=True):
            return self.client.post(reverse("office_add"), data | changes)

    def test_booking_is_saved_with_the_price_worked_out(self):
        self.client.force_login(self.staff)
        self.assertEqual(self.add().status_code, 302)
        booking = Booking.objects.get()
        self.assertEqual(booking.total, 230)
        self.assertEqual(booking.status, Status.CONFIRMED)
        self.assertEqual((booking.street_address, booking.staff_notes), ("1 Example St", "Called on Monday"))
        self.assertEqual(mail.outbox, [])  # No address, and the office knows about its own booking.

    def test_customer_is_emailed_when_there_is_an_address(self):
        self.add(email="phone@example.com", confirmed="")
        self.assertEqual([message.to for message in mail.outbox], [["phone@example.com"]])
        self.assertEqual(Booking.objects.get().status, Status.NEW)

    def test_typed_price_and_commercial_jobs(self):
        self.add(total="199.50")
        self.assertEqual(Booking.objects.get().total, Decimal("199.50"))
        self.add(service="commercial-cleaning", slot=self.slots[1].pk)
        commercial = Booking.objects.order_by("pk").last()
        self.assertIsNone(commercial.total)
        self.assertEqual(commercial.bedrooms, 0)

    def test_same_slot_rules_as_the_website(self):
        self.change_settings(teams=1)
        self.make(Status.CONFIRMED)
        self.assertContains(self.add(), "has just been taken")
        self.assertContains(self.add(service=LEASE, slot=self.slots[2].pk), "Please choose an earlier start")
        self.assertContains(self.add(date=self.today.isoformat()), "from tomorrow onwards")
        DayOff.objects.create(date=self.day)
        self.assertContains(self.add(slot=self.slots[1].pk), "We are closed")
        self.assertEqual(Booking.objects.count(), 1)

    def test_returning_customer_is_matched(self):
        known = self.make().customer
        self.add(phone="+61 400 000 000", slot=self.slots[1].pk)
        booking = Booking.objects.order_by("pk").last()
        self.assertEqual(booking.customer, known)
        self.assertIn("Called on Monday", booking.staff_notes)
        self.assertIn("Name: Phone Person", booking.staff_notes)
        self.assertNotIn("Email:", booking.staff_notes)


class ChartTests(OfficeTestCase):
    def series(self, data, key, number=0):
        return data[key]["series"][number]["values"]

    def test_charts_without_data_show_a_friendly_message(self):
        page = self.client.get(reverse("office_charts"))
        self.assertContains(page, "No income yet")
        self.assertContains(page, "Nothing to show yet", count=4)

    def test_numbers(self):
        now = timezone.now()
        last_month = timezone.localtime().replace(day=1, hour=12) - timedelta(days=5)
        long_ago = now - timedelta(days=500)
        self.make(Status.DONE, last_month.date(), total=100, created=last_month)
        self.make(Status.DONE, self.today, total=250)
        self.make(Status.CONFIRMED, self.today, total=999)
        self.make(Status.CANCELLED, self.today, phone="0400 111 111", slug=LEASE, total=999)
        self.make(Status.DONE, long_ago.date(), phone="0400 222 222", total=999, created=long_ago)
        self.make(Status.NEW, phone="0400 222 222", slug=LEASE)
        data = chart_data()
        self.assertEqual(len(data["bookings"]["labels"]), 12)
        self.assertEqual(self.series(data, "bookings")[-2:], [1, 4])
        self.assertEqual(self.series(data, "income")[-2:], [100, 250])  # Done jobs only.
        self.assertEqual(sum(self.series(data, "income")), 350)
        self.assertEqual(self.series(data, "customers", 0)[-2:], [1, 1])  # New
        self.assertEqual(self.series(data, "customers", 1)[-2:], [0, 2])  # Returning
        self.assertEqual(data["services"]["labels"], ["House cleaning", "End of lease cleaning"])
        self.assertEqual(self.series(data, "services"), [3, 1])
        self.assertEqual(self.series(data, "suburbs"), [4])
        self.assertContains(self.client.get(reverse("office_charts")), "$250")
