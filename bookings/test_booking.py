"""Prices, free times, double booking, auto-confirm, customer matching and the public form."""

from datetime import date, datetime, timedelta
from decimal import Decimal
from unittest.mock import patch
from zoneinfo import ZoneInfo

from django.contrib.auth import get_user_model
from django.core.cache import cache
from django.test import TestCase, override_settings
from django.urls import reverse
from django.utils import timezone

from .availability import Calendar, next_open_day
from .models import Booking, BusinessSettings, Customer, DayOff, Extra, Frequency, Service, TimeSlot
from .pricing import work_out_price

HOUSE, LEASE, DEEP = "house-cleaning", "end-of-lease-cleaning", "disinfectant-and-deep-cleaning"


class BookingTestCase(TestCase):
    def setUp(self):
        cache.clear()
        BusinessSettings.load()
        self.change_settings(teams=2)
        self.day = timezone.localdate() + timedelta(days=10)
        self.slots = list(TimeSlot.objects.all())

    def service(self, slug):
        return Service.objects.get(slug=slug)

    def change_settings(self, **values):
        BusinessSettings.objects.update(**values)

    def add_booking(self, slug=HOUSE, slot=0, status=Booking.Status.CONFIRMED, day=None):
        customer = Customer.objects.create(name="Someone Else", phone="0400 999 999")
        return Booking.objects.create(
            customer=customer,
            service=self.service(slug),
            suburb="Marrickville",
            date=day or self.day,
            slot=self.slots[slot],
            status=status,
        )

    def form_data(self, **changes):
        data = {
            "service": HOUSE,
            "bedrooms": 2,
            "bathrooms": 1,
            "frequency": Frequency.objects.get(name="Once").pk,
            "customer_says": "new",
            "accept_terms": "on",
            "name": "Test Person",
            "phone": "0400 000 000",
            "email": "test@example.com",
            "suburb": "Newtown",
            "date": self.day.isoformat(),
            "slot": self.slots[0].pk,
            "website": "",
        }
        return data | changes

    def send(self, **changes):
        return self.client.post(reverse("book"), self.form_data(**changes))

    def states(self, slug=HOUSE, day=None):
        day = day or self.day
        return [state for _, state in Calendar(day, day).statuses(day, self.service(slug))]


class PriceTests(BookingTestCase):
    def total(self, slug, bedrooms, bathrooms, extras=(), frequency=None):
        extras = [Extra.objects.get(name=name) for name in extras]
        frequency = frequency and Frequency.objects.get(name=frequency)
        breakdown, total = work_out_price(self.service(slug), bedrooms, bathrooms, extras, frequency)
        self.assertEqual(sum(Decimal(line["amount"]) for line in breakdown), total)
        return total

    def test_prices_by_rooms_and_extras(self):
        self.assertEqual(self.total(LEASE, 2, 1, ["Oven"]), 340)
        self.assertEqual(self.total(HOUSE, 3, 2), 185)
        self.assertEqual(self.total(DEEP, 1, 1), 210)

    def test_windows_are_charged_per_bedroom_and_a_studio_counts_as_one(self):
        self.assertEqual(self.total(HOUSE, 3, 1, ["Inside windows"]), 60 + 75 + 25 + 45)
        self.assertEqual(self.total(HOUSE, 0, 1, ["Inside windows"]), 60 + 25 + 15)

    def test_discount_is_rounded_to_whole_dollars(self):
        self.assertEqual(self.total(HOUSE, 2, 1, frequency="Weekly"), 135 - 20)  # 20.25
        self.assertEqual(self.total(HOUSE, 2, 1, frequency="Fortnightly"), 135 - 14)  # 13.50

    def test_discount_is_for_house_cleaning_only(self):
        self.assertEqual(self.total(LEASE, 2, 1, frequency="Weekly"), 285)


class FreeTimeTests(BookingTestCase):
    def test_a_window_is_full_when_every_team_is_busy(self):
        self.add_booking()
        self.assertEqual(self.states(), ["open", "open", "open"])
        self.add_booking(status=Booking.Status.DONE)
        self.assertEqual(self.states(), ["full", "open", "open"])
        self.change_settings(teams=3)
        self.assertEqual(self.states(), ["open", "open", "open"])

    def test_only_confirmed_bookings_close_a_time(self):
        self.change_settings(teams=1)
        booking = self.add_booking()
        self.assertEqual(self.states()[0], "full")
        for status in [Booking.Status.NEW, Booking.Status.DECLINED, Booking.Status.CANCELLED]:
            with self.subTest(status=status):
                booking.status = status
                booking.save()
                self.assertEqual(self.states()[0], "open")

    def test_a_booking_closes_only_its_own_time(self):
        self.change_settings(teams=1)
        self.assertEqual(self.states(LEASE), ["open", "open", "too_late"])
        self.add_booking(slot=1)
        self.assertEqual(self.states(LEASE), ["open", "full", "too_late"])
        self.add_booking(LEASE, slot=0, day=self.day + timedelta(days=1))
        self.assertEqual(self.states(HOUSE, self.day + timedelta(days=1)), ["full", "open", "open"])

    def test_overlap_of_a_long_job_is_known_to_the_office(self):
        self.change_settings(teams=1)
        self.add_booking(LEASE, slot=0)
        calendar = Calendar(self.day, self.day)
        found = [calendar.overlaps(self.day, slot, self.service(HOUSE)) for slot in self.slots]
        self.assertEqual(found, [True, True, False])

    def test_a_long_job_cannot_jump_over_a_switched_off_window(self):
        TimeSlot.objects.filter(pk=self.slots[1].pk).update(active=False)
        self.assertEqual(self.states(LEASE), ["too_late", "too_late"])

    def test_next_open_day_skips_days_off_and_full_days(self):
        self.change_settings(teams=1)
        tomorrow = timezone.localdate() + timedelta(days=1)
        DayOff.objects.create(date=tomorrow)
        for slot in range(3):
            self.add_booking(slot=slot, day=tomorrow + timedelta(days=1))
        found = next_open_day(self.service(HOUSE), BusinessSettings.load())
        self.assertEqual(found, tomorrow + timedelta(days=2))

    def test_availability_address(self):
        url = reverse("availability")
        self.change_settings(teams=1)
        self.add_booking()
        data = self.client.get(url, {"service": HOUSE, "date": self.day.isoformat()}).json()
        self.assertEqual([slot["status"] for slot in data["slots"]], ["full", "open", "open"])
        self.assertEqual(data["message"], "")
        self.assertIsNone(data["suggestion"])

        DayOff.objects.create(date=self.day)
        data = self.client.get(url, {"service": HOUSE, "date": self.day.isoformat()}).json()
        self.assertIn("closed", data["message"])
        self.assertEqual(data["suggestion"]["date"], (self.day + timedelta(days=1)).isoformat())

        for wrong in [{}, {"service": HOUSE, "date": "2030-02-31"}, {"service": "nothing", "date": "2030-01-01"}]:
            with self.subTest(wrong=wrong):
                self.assertEqual(self.client.get(url, wrong).status_code, 400)


class PublicFormTests(BookingTestCase):
    def assertRefused(self, response, field, status=400):
        self.assertEqual(response.status_code, status)
        self.assertIn(field, response.context["form"].errors)

    def test_booking_is_saved_and_the_customer_sees_the_number(self):
        response = self.client.post(reverse("book"), self.form_data(), follow=True)
        booking = Booking.objects.get()
        self.assertContains(response, booking.number)
        self.assertEqual(booking.status, Booking.Status.NEW)
        self.assertEqual(booking.total, 135)
        self.assertNotContains(response, "0400 000 000")
        self.assertNotContains(response, "test@example.com")

    def test_answer_about_earlier_bookings_is_for_staff_only(self):
        for says in ["returning", "new"]:  # The first answer is wrong, and so is the second.
            slot = self.slots[0 if says == "returning" else 1].pk
            page = self.client.post(reverse("book"), self.form_data(customer_says=says, slot=slot), follow=True)
            for text in ["no earlier booking", "xisting customer", "booked before"]:
                self.assertNotContains(page, text)
        second, first = Booking.objects.order_by("-pk")
        self.assertEqual((first.customer_says, second.customer_says), ("returning", "new"))
        self.client.force_login(get_user_model().objects.create_superuser("owner"))
        page = self.client.get(reverse("office_booking", args=[first.pk]))
        self.assertContains(page, "I have booked before")
        self.assertContains(page, "We found no earlier booking")
        page = self.client.get(reverse("office_booking", args=[second.pk]))
        self.assertContains(page, "Existing customer")
        self.assertContains(page, "I am a new customer")

    def test_price_from_the_browser_is_ignored(self):
        oven = Extra.objects.get(name="Oven")
        self.send(total="1", price_breakdown="[]", status="confirmed", extras=[oven.pk])
        booking = Booking.objects.get()
        self.assertEqual(booking.total, 135)
        self.assertEqual(booking.status, Booking.Status.NEW)

    def test_bad_days_are_refused(self):
        today = timezone.localdate()
        DayOff.objects.create(date=self.day)
        for day in [today - timedelta(days=1), today, self.day, today + timedelta(days=91)]:
            with self.subTest(day=day):
                self.assertRefused(self.send(date=day.isoformat()), "date")
        self.assertFalse(Booking.objects.exists())

    def test_today_is_the_day_in_sydney(self):
        # 8 pm on 1 June in UTC is already 2 June in Sydney.
        now = datetime(2030, 6, 1, 20, 0, tzinfo=ZoneInfo("UTC"))
        with patch("django.utils.timezone.now", return_value=now):
            self.assertRefused(self.send(date="2030-06-02"), "date")
            self.assertEqual(self.send(date="2030-06-03").status_code, 302)
        self.assertEqual(Booking.objects.get().date, date(2030, 6, 3))

    def test_last_place_cannot_be_taken_twice(self):
        self.change_settings(teams=1)
        self.assertEqual(self.send().status_code, 302)
        Booking.objects.update(status=Booking.Status.CONFIRMED)
        response = self.send(name="Second Person", phone="0400 111 111", email="second@example.com")
        self.assertRefused(response, "slot", status=409)
        self.assertContains(response, "This time is already booked", status_code=409)
        self.assertContains(response, 'value="Second Person"', status_code=409)
        self.assertEqual(Booking.objects.count(), 1)
        self.assertEqual(Customer.objects.count(), 1)

    def test_a_request_does_not_close_the_time_for_others(self):
        self.change_settings(teams=1)
        self.send()
        second = self.send(name="Second Person", phone="0400 111 111", email="second@example.com")
        self.assertEqual(second.status_code, 302)
        self.assertEqual(Booking.objects.filter(status="new").count(), 2)

    def test_the_same_form_sent_twice_makes_one_booking(self):
        key = self.client.get(reverse("home")).context["form"]["form_key"].value()
        self.assertEqual(self.send(form_key=key).url, self.send(form_key=key).url)
        self.assertEqual(Booking.objects.count(), 1)
        self.send(form_key=key, slot=self.slots[1].pk)  # Went back and chose another time
        self.assertEqual(Booking.objects.count(), 2)

    def test_a_long_job_cannot_start_in_the_last_window(self):
        self.assertRefused(self.send(service=LEASE, slot=self.slots[2].pk), "slot", status=409)

    def test_wrong_answers_are_refused(self):
        for field, value in [
            ("name", ""),
            ("phone", "123"),
            ("email", "nobody"),
            ("suburb", ""),
            ("slot", "999"),
            ("bedrooms", "7"),
            ("bathrooms", "0"),
            ("service", "commercial-cleaning"),
            ("service", ""),
            ("customer_says", ""),
            ("customer_says", "vip"),
        ]:
            with self.subTest(field=field):
                self.assertRefused(self.send(**{field: value}), field)
        self.assertFalse(Customer.objects.exists())

    def test_trap_field_stops_spam(self):
        self.assertEqual(self.send(website="http://spam.example").status_code, 400)
        self.assertFalse(Booking.objects.exists())

    @override_settings(BOOKINGS_PER_HOUR=2)
    def test_too_many_requests_are_stopped(self):
        self.send(name="")  # A mistake in the form does not count.
        self.assertEqual([self.send().status_code for _ in range(2)], [302, 302])
        self.assertEqual(self.send(slot=self.slots[1].pk).status_code, 429)
        self.assertEqual(Booking.objects.count(), 2)

    @override_settings(BOOKINGS_PER_HOUR=1, BEHIND_PROXY=True)
    def test_limit_behind_a_proxy_uses_the_address_the_proxy_added(self):
        def send(address, **changes):
            headers = {"HTTP_X_FORWARDED_FOR": address}
            return self.client.post(reverse("book"), self.form_data(**changes), **headers).status_code

        self.assertEqual(send("1.1.1.1, 2.2.2.2"), 302)
        self.assertEqual(send("9.9.9.9, 2.2.2.2"), 429)
        self.assertEqual(send("1.1.1.1, 3.3.3.3"), 302)

    def test_form_needs_a_csrf_token(self):
        client = self.client_class(enforce_csrf_checks=True)
        self.assertEqual(client.post(reverse("book"), self.form_data()).status_code, 403)

    def test_opening_the_form_address_goes_home(self):
        self.assertRedirects(self.client.get(reverse("book")), reverse("home"))


class AutoConfirmTests(BookingTestCase):
    def status_after(self, **changes):
        self.assertEqual(self.send(**changes).status_code, 302)
        return Booking.objects.order_by("pk").last().status

    def test_house_cleaning_confirms_by_itself(self):
        self.change_settings(auto_confirm=True)
        self.assertEqual(self.status_after(suburb="newtown "), "confirmed")
        self.assertEqual(Booking.objects.get().suburb, "Newtown")

    def test_it_waits_when_a_long_job_or_another_request_is_in_the_way(self):
        self.change_settings(auto_confirm=True, teams=1)
        self.add_booking(LEASE, slot=0)
        self.assertEqual(self.status_after(slot=self.slots[1].pk), "new")
        self.add_booking(slot=2, status=Booking.Status.NEW)
        self.assertEqual(self.status_after(slot=self.slots[2].pk), "new")

    def test_everything_else_waits(self):
        self.assertEqual(self.status_after(), "new")  # The switch is off.
        self.change_settings(auto_confirm=True, teams=9)
        self.assertEqual(self.status_after(suburb="Newcastle"), "new")
        self.assertEqual(self.status_after(service=LEASE), "new")
        Service.objects.filter(slug=HOUSE).update(can_auto_confirm=False)
        self.assertEqual(self.status_after(), "new")


class CustomerMatchTests(BookingTestCase):
    def setUp(self):
        super().setUp()
        self.known = Customer.objects.create(name="Test Person", phone="0400 000 000", email="test@example.com")

    def test_same_phone_or_email_is_the_same_customer(self):
        self.send(phone="+61 400 000 000", email="other@example.com")
        self.send(phone="0400 222 222", email="TEST@example.com")
        self.assertEqual(Customer.objects.count(), 1)
        self.assertEqual(self.known.bookings.count(), 2)

    def test_new_phone_and_email_is_a_new_customer(self):
        self.send(phone="0400 222 222", email="other@example.com")
        self.assertEqual(Customer.objects.count(), 2)

    def test_saved_details_are_kept_and_differences_are_noted_for_staff(self):
        self.send(name="Other Name", email="other@example.com")
        self.known.refresh_from_db()
        self.assertEqual((self.known.name, self.known.email), ("Test Person", "test@example.com"))
        notes = Booking.objects.get().staff_notes
        self.assertIn("Other Name", notes)
        self.assertIn("other@example.com", notes)

    def test_only_staff_see_that_a_customer_is_known(self):
        self.send()
        page = self.client.post(reverse("book"), self.form_data(name="Other Name"), follow=True)
        self.assertNotContains(page, "xisting customer")
        self.assertNotContains(page, "Test Person")
        self.assertNotContains(page, "Other Name")
        self.client.force_login(get_user_model().objects.create_superuser("owner", password="test-only"))
        bookings = self.client.get(reverse("admin:bookings_booking_changelist"))
        self.assertContains(bookings, "Existing customer", count=1)
        self.assertContains(bookings, "New customer", count=1)


class PageTests(BookingTestCase):
    def test_home_page_uses_the_database(self):
        self.change_settings(phone="(02) 5550 0199", hours="Every day\n8 am to 5 pm", whatsapp_number="0400 000 000")
        Service.objects.filter(slug=HOUSE).update(name="Barbecue")
        page = self.client.get(reverse("home"))
        for text in ["(02) 5550 0199", "Barbecue", "Blacktown", "Open Every day, 8 am to 5 pm.", "wa.me/61400000000"]:
            with self.subTest(text=text):
                self.assertContains(page, text)

    def test_floating_call_and_whatsapp_buttons(self):
        self.change_settings(phone="(02) 5550 0199", whatsapp_number="0400 000 000")
        for url in [reverse("home"), self.add_booking().get_absolute_url()]:
            page = self.client.get(url)
            self.assertContains(page, 'class="call" href="tel:+61255500199"', count=1)
            self.assertContains(page, 'href="https://wa.me/61400000000?text=Hi%20Nep-Axis%2C%20I%20have')
        self.change_settings(phone="")
        self.assertNotContains(self.client.get(reverse("home")), "tel:")

    def test_demo_office_is_gone(self):
        page = self.client.get(reverse("home"))
        self.assertNotContains(page, "#office")
        self.assertNotContains(page, "Open bookings")

    def test_whatsapp_button_shows_only_with_a_number(self):
        self.change_settings(whatsapp_number="")
        booking = self.add_booking()
        self.assertNotContains(self.client.get(booking.get_absolute_url()), "Message us on WhatsApp")
        self.change_settings(whatsapp_number="0400 000 000")
        page = self.client.get(booking.get_absolute_url())
        self.assertContains(page, "Message us on WhatsApp")
        self.assertContains(page, f"booking%20number%20is%20{booking.number}")

    def test_every_status_has_a_page(self):
        booking = self.add_booking()
        for status in Booking.Status.values:
            with self.subTest(status=status):
                Booking.objects.update(status=status)
                self.assertContains(self.client.get(booking.get_absolute_url()), booking.number)

    def test_wrong_link_is_not_found(self):
        url = "/booking/00000000-0000-4000-8000-000000000000/"
        self.assertEqual(self.client.get(url).status_code, 404)


class AdminBookingTests(BookingTestCase):
    def setUp(self):
        super().setUp()
        self.client.force_login(get_user_model().objects.create_superuser("owner", password="test-only"))
        self.customer = Customer.objects.create(name="Test Person", phone="0400 000 000")

    def save(self, booking=None, **changes):
        name = "change" if booking else "add"
        data = {
            "status": "new",
            "customer": self.customer.pk,
            "service": self.service(HOUSE).pk,
            "bedrooms": 2,
            "bathrooms": 1,
            "date": self.day.isoformat(),
            "slot": self.slots[0].pk,
            "suburb": "Newtown",
            "total": "",
            "bookingextra_set-TOTAL_FORMS": 1,
            "bookingextra_set-INITIAL_FORMS": 0,
            "bookingextra_set-0-extra": "" if booking else Extra.objects.get(name="Oven").pk,
        }
        url = reverse(f"admin:bookings_booking_{name}", args=[booking.pk] if booking else [])
        return self.client.post(url, data | changes)

    def test_empty_total_is_worked_out_with_extras(self):
        self.assertEqual(self.save().status_code, 302)
        booking = Booking.objects.get()
        self.assertEqual(booking.total, 190)
        self.assertEqual(booking.price_breakdown[-1], {"label": "Oven", "amount": "55.00"})

    def test_typed_total_is_kept(self):
        self.save(total="200")
        booking = Booking.objects.get()
        self.assertEqual(booking.total, 200)
        self.assertEqual(booking.price_breakdown, [{"label": "Price set by the office", "amount": "200"}])

    def test_commercial_total_stays_empty(self):
        self.save(service=self.service("commercial-cleaning").pk)
        self.assertIsNone(Booking.objects.get().total)

    def test_full_time_and_day_off_are_refused(self):
        self.change_settings(teams=1)
        self.add_booking()
        self.assertContains(self.save(), "This time is already booked")
        DayOff.objects.create(date=self.day)
        self.assertContains(self.save(slot=self.slots[1].pk), "This is a day off")
        self.assertEqual(Booking.objects.count(), 1)

    def test_a_full_booking_can_still_be_edited(self):
        self.change_settings(teams=1)
        booking = self.add_booking()
        self.assertEqual(self.save(booking, suburb="Bondi").status_code, 302)
        booking.refresh_from_db()
        self.assertEqual(booking.suburb, "Bondi")

    def test_a_cancelled_booking_needs_a_free_place_to_come_back(self):
        self.change_settings(teams=1)
        cancelled = self.add_booking(status=Booking.Status.CANCELLED)
        self.add_booking()
        self.assertContains(self.save(cancelled, status="confirmed"), "This time is already booked")
