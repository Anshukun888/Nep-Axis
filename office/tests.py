from datetime import datetime, timedelta
from decimal import Decimal
from io import BytesIO
from time import time
from unittest.mock import patch

from django.contrib import admin
from django.contrib.auth import get_user_model
from django.contrib.auth.models import Group, Permission
from django.core import mail
from django.test import override_settings
from django.urls import reverse
from django.utils import timezone
from openpyxl import load_workbook

from bookings.models import Booking, Customer, DayOff, Extra
from bookings.test_booking import HOUSE, LEASE, BookingTestCase
from bookings.test_emails import BROKEN

from .stats import chart_data, dashboard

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
            suburb="Newtown",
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
        self.assertEqual(self.client.get(reverse("admin:export")).status_code, 403)
        page = self.client.get(reverse("admin:index"))
        self.assertNotIn("dashboard", page.context)
        self.assertNotContains(page, "Income")
        self.assertNotContains(self.client.get(reverse("office_home")), "Income")
        self.client.force_login(self.owner)
        self.assertRedirects(self.client.get(reverse("office_charts")), reverse("admin:index"))
        self.assertContains(self.client.get(reverse("admin:index")), "Income")
        self.client.logout()
        self.assertEqual(self.client.get(reverse("admin:export")).status_code, 302)

    def test_each_login_page_has_a_button_to_the_other(self):
        self.client.logout()
        self.assertContains(self.client.get(reverse("office_login")), f'href="{reverse("admin:login")}"')
        page = self.client.get(reverse("admin:login"))
        self.assertContains(page, "Admin login")
        self.assertContains(page, f'href="{reverse("office_login")}"')
        response = self.client.post(reverse("admin:login"), {"username": "owner", "password": "test-only", "next": page.context["next"]})
        self.assertRedirects(response, reverse("admin:index"))
        # The button in the menu logs out first
        response = self.client.post(reverse("office_logout"), {"next": reverse("office_login")})
        self.assertRedirects(response, reverse("office_login"))
        self.assertEqual(self.client.get(reverse("office_home")).status_code, 302)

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


@override_settings(WRONG_PASSWORDS_ALLOWED=3, WRONG_PASSWORD_WAIT=15 * 60)
class LoginLimitTests(OfficeTestCase):
    MESSAGE = "Too many wrong passwords"

    def setUp(self):
        super().setUp()
        self.client.logout()

    def log_in(self, password="test-only", page="office_login", username="owner", **headers):
        return self.client.post(reverse(page), {"username": username, "password": password}, **headers)

    def fail_login(self, times, **options):
        for _ in range(times):
            self.assertNotContains(self.log_in("wrong", **options), self.MESSAGE)

    def test_right_password_works_before_the_limit(self):
        self.fail_login(2)
        self.assertEqual(self.log_in().status_code, 302)

    def test_even_the_right_password_waits_after_the_limit(self):
        self.fail_login(3)
        self.assertContains(self.log_in(), self.MESSAGE)
        self.assertNotIn("_auth_user_id", self.client.session)

    def test_both_login_pages_and_all_usernames_share_the_limit(self):
        self.fail_login(1)
        self.fail_login(1, page="admin:login")
        self.fail_login(1, username="helper")
        for page in ["office_login", "admin:login"]:
            with self.subTest(page=page):
                self.assertContains(self.log_in(page=page), self.MESSAGE)

    def test_login_opens_again_after_the_wait(self):
        self.fail_login(3)
        self.assertContains(self.log_in(), self.MESSAGE)
        with patch("time.time", return_value=time() + 15 * 60 + 1):
            self.assertEqual(self.log_in().status_code, 302)

    def test_right_passwords_and_empty_forms_do_not_count(self):
        for _ in range(4):
            self.assertEqual(self.log_in().status_code, 302)
            self.client.logout()
            self.log_in("")
        self.assertEqual(self.log_in().status_code, 302)

    @override_settings(BEHIND_PROXY=True)
    def test_other_connections_can_still_log_in(self):
        self.fail_login(3, HTTP_X_FORWARDED_FOR="2.2.2.2")
        self.assertContains(self.log_in(HTTP_X_FORWARDED_FOR="9.9.9.9, 2.2.2.2"), self.MESSAGE)
        self.assertEqual(self.log_in(HTTP_X_FORWARDED_FOR="3.3.3.3").status_code, 302)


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
            "suburb": "Newtown",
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
        self.assertEqual(booking.total, 190)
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
        self.assertContains(self.add(), "This time is already booked")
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
        for period in ["", "30", "all", "nonsense"]:
            page = self.client.get(reverse("admin:index"), {"period": period})
            self.assertContains(page, "No income yet")
            self.assertContains(page, "Nothing to show for this time", count=7)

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
        self.assertEqual(self.series(data, "statuses"), [1, 1, 0, 1, 2])
        self.assertEqual(sum(self.series(data, "weekdays")), 4)
        self.assertEqual(self.series(chart_data(everything=True), "services"), [4, 1])
        self.assertContains(self.client.get(reverse("admin:index")), "$250")

    def test_main_numbers_for_the_chosen_time(self):
        now = timezone.now()
        before, long_ago = now - timedelta(days=40), now - timedelta(days=500)
        self.make(Status.DONE, self.today, total=250)
        self.make(Status.DECLINED, self.today, phone="0400 111 111", slug=LEASE)
        self.make(Status.NEW, phone="0400 333 333")
        self.make(Status.CONFIRMED, total=90)
        self.make(Status.DONE, before.date(), phone="0400 222 222", total=100, created=before)
        self.make(Status.DONE, long_ago.date(), phone="0400 222 222", total=999, created=long_ago)

        def tiles(period):
            return {tile["name"]: tile for tile in dashboard(period)["tiles"]}

        found = tiles("30")
        values = {name: tile["value"] for name, tile in found.items()}
        self.assertEqual((values["Income"], values["Bookings received"], values["Jobs done"]), (250, 4, 1))
        self.assertEqual((values["New customers"], values["Accepted"]), (3, 67))
        self.assertEqual((values["Waiting for your answer"], found["Confirmed jobs ahead"]["worth"]), (1, 90))
        self.assertEqual((found["Income"]["change"], found["Bookings received"]["change"]), (150, 3))
        self.assertEqual(tiles("90")["Income"]["value"], 350)
        self.assertEqual(tiles("all")["Income"]["value"], 1349)
        self.assertNotIn("change", tiles("all")["Income"])


class AlreadyBookedTests(OfficeTestCase):
    """Two customers asked for the same time. Only one of them can be confirmed."""

    def setUp(self):
        super().setUp()
        self.change_settings(teams=1)
        self.first = self.make(Status.CONFIRMED)
        self.second = self.make(Status.NEW, phone="0400 111 111")

    def test_a_second_booking_cannot_be_confirmed(self):
        response = self.change(self.second, "confirmed")
        self.assertContains(response, "already booked by a confirmed job")
        self.assertEqual(self.second.status, Status.NEW)
        self.assertEqual(mail.outbox, [])

    def test_staff_see_the_warning_and_no_confirm_button(self):
        for url in [reverse("office_home"), reverse("office_booking", args=[self.second.pk])]:
            page = self.client.get(url)
            self.assertContains(page, "This time is already booked")
            self.assertNotContains(page, reverse("office_status", args=[self.second.pk, "confirmed"]))
            self.assertContains(page, reverse("office_status", args=[self.second.pk, "declined"]))

    def test_it_can_be_confirmed_when_the_first_one_is_cancelled_or_a_team_is_added(self):
        self.change_settings(teams=2)
        self.assertNotContains(self.client.get(reverse("office_home")), "This time is already booked")
        self.change_settings(teams=1)
        self.change(self.first, "cancelled")
        self.change(self.second, "confirmed")
        self.assertEqual(self.second.status, Status.CONFIRMED)

    def test_a_long_job_that_may_overlap_gives_a_warning_only(self):
        long_job = self.make(Status.NEW, slug=LEASE, day=self.day + timedelta(days=1))
        self.assertNotContains(self.client.get(reverse("office_home")), "may still be running")
        self.make(Status.CONFIRMED, slot=1, day=self.day + timedelta(days=1))
        self.assertContains(self.client.get(reverse("office_home")), "may still be running", count=1)
        self.change(long_job, "confirmed")
        self.assertEqual(long_job.status, Status.CONFIRMED)

    def test_two_requests_for_one_time(self):
        day = self.day + timedelta(days=1)
        one, two = self.make(day=day), self.make(day=day, phone="0400 222 222")
        self.assertContains(self.client.get(reverse("office_home")), "1 more request for this time", count=2)
        self.change(one, "confirmed")
        self.change(two, "confirmed")
        self.assertEqual((one.status, two.status), (Status.CONFIRMED, Status.NEW))

    def test_the_admin_refuses_it_too(self):
        data = {"action": "confirm_bookings", "_selected_action": [self.second.pk]}
        page = self.client.post(reverse("admin:bookings_booking_changelist"), data, follow=True)
        self.assertContains(page, "was not confirmed")
        self.second.refresh_from_db()
        self.assertEqual(self.second.status, Status.NEW)


class WeekAndSearchTests(OfficeTestCase):
    def test_week_shows_jobs_free_times_and_days_off(self):
        self.change_settings(teams=1)
        booking = self.make(Status.CONFIRMED, slug=LEASE)
        DayOff.objects.create(date=self.day + timedelta(days=7))
        page = self.client.get(reverse("office_week"), {"day": self.day.isoformat()})
        day = next(day for day in page.context["days"] if day["date"] == self.day)
        self.assertEqual([[job["goes_on"] for job in w["jobs"]] for w in day["windows"]], [[False], [True], []])
        self.assertEqual([w["can_add"] for w in day["windows"]], [False, True, True])
        self.assertContains(page, reverse("office_booking", args=[booking.pk]))
        self.assertContains(page, f"?date={self.day.isoformat()}&amp;slot={self.slots[2].pk}")
        later = self.client.get(reverse("office_week"), {"day": (self.day + timedelta(days=7)).isoformat()})
        self.assertContains(later, "Day off")

    def test_week_survives_a_wrong_day(self):
        for day in ["", "nonsense", "2030-02-31", "0001-01-01", "9999-12-31"]:
            with self.subTest(day=day):
                page = self.client.get(reverse("office_week"), {"day": day})
                self.assertTrue(page.context["this_week"])

    def test_week_link_fills_in_the_form(self):
        url = reverse("office_add")
        form = self.client.get(url, {"date": self.day.isoformat(), "slot": self.slots[1].pk}).context["form"]
        self.assertEqual((form["date"].value(), form["slot"].value()), (self.day, str(self.slots[1].pk)))
        self.assertEqual(self.client.get(url, {"date": "nonsense", "slot": "x"}).status_code, 200)

    def test_search_and_filter(self):
        first = self.make(Status.CONFIRMED, phone="0400 123 456")
        second = self.make(Status.NEW, phone="0400 777 888", slot=1)

        def found(q="", status=""):
            url = reverse("office_bookings") + (f"?status={status}" if status else "")
            return set(self.client.post(url, {"q": q}, follow=True).context["page"].object_list)

        self.assertEqual(found(), {first, second})
        self.assertEqual(found(status="new"), {second})
        for words in [first.number, "person 456", "0400 123 456", "+61 400 123", "123456"]:
            with self.subTest(words=words):
                self.assertEqual(found(q=words), {first})
        self.assertEqual(found(q="newtown", status="confirmed"), {first})
        self.assertEqual(found(q="nobody"), set())

    def test_pages_need_a_login(self):
        self.client.logout()
        for name in ["office_week", "office_bookings"]:
            self.assertIn(reverse("office_login"), self.client.get(reverse(name)).url)


class SettingsPageTests(OfficeTestCase):
    def test_every_admin_page_has_a_card(self):
        page = self.client.get(reverse("admin:index"))
        for model in admin.site._registry:
            if model is not Group:  # Only for developers
                url = reverse(f"admin:{model._meta.app_label}_{model._meta.model_name}_changelist")
                with self.subTest(model=model):
                    self.assertContains(page, f'<li><a href="{url}">')

    def test_staff_see_only_their_own_cards(self):
        self.client.force_login(self.staff)
        page = self.client.get(reverse("admin:index"))
        self.assertContains(page, "All bookings")
        for name in ["Business settings", "Main services", "Logins", "Dashboard"]:
            self.assertNotContains(page, name)


class ExportTests(OfficeTestCase):
    def test_every_table_is_in_the_excel_file(self):
        booking = self.make(Status.CONFIRMED, total=Decimal("135.50"))
        booking.extras.add(Extra.objects.get(name="Oven"))
        Customer.objects.update(name='=HYPERLINK("http://evil.example")\x07')
        response = self.client.get(reverse("admin:export"))
        self.assertIn(f"nep-axis-{self.today}.xlsx", response["Content-Disposition"])
        self.assertIn("no-store", response["Cache-Control"])
        book = load_workbook(BytesIO(response.content))
        for name in ["Bookings", "Customers", "Services", "Suburbs", "Emails", "Questions", "Types of cleaning"]:
            self.assertIn(name, book.sheetnames)
        names, row = book["Bookings"].iter_rows()
        cells = dict(zip([cell.value for cell in names], row))
        self.assertEqual(cells["Number"].value, booking.number)
        self.assertEqual(cells["Status"].value, "Confirmed")
        self.assertEqual(cells["Total"].value, 135.5)
        self.assertEqual(cells["Extras"].value, "Oven")
        self.assertEqual(cells["Date"].value, datetime(self.day.year, self.day.month, self.day.day))
        # Text typed by a visitor is never a formula
        self.assertEqual((cells["Customer"].value, cells["Customer"].data_type), ('=HYPERLINK("http://evil.example")', "s"))
        self.assertNotIn(str(booking.token).encode(), response.content)
        self.assertNotIn("Token", cells)
        self.assertFalse([name for name in book.sheetnames if "ser" in name and name != "Services"])  # No logins


class EditAndDeleteTests(OfficeTestCase):
    def test_lists_have_edit_and_delete_buttons_for_those_who_may(self):
        booking = self.make()
        change, delete = (reverse(f"admin:bookings_booking_{name}", args=[booking.pk]) for name in ["change", "delete"])
        for url in [reverse("admin:bookings_booking_changelist"), reverse("admin:index")]:
            page = self.client.get(url)
            self.assertContains(page, f'href="{change}" aria-label="Edit')
            self.assertContains(page, f'href="{delete}" aria-label="Delete')
        self.client.force_login(self.staff)
        page = self.client.get(reverse("admin:bookings_booking_changelist"))
        self.assertContains(page, f'href="{change}" aria-label="Edit')
        self.assertNotContains(page, "row-btn delete")
        self.assertEqual(self.client.post(delete, {"post": "yes"}).status_code, 403)
        self.client.force_login(self.owner)
        self.client.post(delete, {"post": "yes"})
        self.assertFalse(Booking.objects.exists())

    def test_every_list_opens(self):
        self.make()
        for model in admin.site._registry:
            url = reverse(f"admin:{model._meta.app_label}_{model._meta.model_name}_changelist")
            with self.subTest(model=model):
                self.assertEqual(self.client.get(url, follow=True).status_code, 200)
