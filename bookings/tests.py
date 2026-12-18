from datetime import date, time
from decimal import Decimal

from django.apps import apps
from django.contrib.auth import get_user_model
from django.core.exceptions import ValidationError
from django.db import IntegrityError, transaction
from django.db.models import ProtectedError
from django.test import SimpleTestCase, TestCase
from django.urls import reverse

from .models import (
    Booking,
    BookingExtra,
    BusinessSettings,
    Customer,
    DayOff,
    EmailLog,
    Extra,
    Frequency,
    RequestCount,
    Service,
    Suburb,
    TimeSlot,
)
from .phones import normalise_phone, validate_phone


def make_booking(**changes):
    values = {
        "service": Service.objects.get(slug="house-cleaning"),
        "suburb": "Newtown",
        "date": date(2030, 1, 15),
        "slot": TimeSlot.objects.first(),
    }
    values.update(changes)
    if "customer" not in values:
        values["customer"] = Customer.objects.create(name="Test Person", phone="0400 000 000")
    return Booking.objects.create(**values)


class PhoneTests(SimpleTestCase):
    def test_same_number_in_different_styles_matches(self):
        for text in [
            "0400 000 000",
            "0400-000-000",
            "+61 400 000 000",
            "+61 (0)400 000 000",
            "(+61) 400 000 000",
            "61400000000",
            "0061 400 000 000",
            "0011 61 400 000 000",
            "400 000 000",
        ]:
            with self.subTest(text=text):
                self.assertEqual(normalise_phone(text), "+61400000000")

    def test_sydney_landline(self):
        for text in ["(02) 5550 0142", "+61 2 5550 0142", "5550 0142"]:
            with self.subTest(text=text):
                self.assertEqual(normalise_phone(text), "+61255500142")

    def test_overseas_number_keeps_its_country(self):
        self.assertEqual(normalise_phone("+64 21 000 0000"), "+64210000000")

    def test_bad_numbers_are_refused(self):
        for text in ["", "abc", "1234", "0400 000 00", "0400 000 0000"]:
            with self.subTest(text=text), self.assertRaises(ValidationError):
                validate_phone(text)


class SampleDataTests(TestCase):
    """The database starts with these prices and times until the owner changes them."""

    def test_services(self):
        rows = Service.objects.values_list(
            "slug", "base_price", "price_per_bedroom", "price_per_bathroom", "slots_needed"
        )
        self.assertEqual(
            list(rows),
            [
                ("end-of-lease-cleaning", 140, 50, 45, 2),
                ("house-cleaning", 60, 25, 25, 1),
                ("commercial-cleaning", 0, 0, 0, 1),
                ("disinfectant-and-deep-cleaning", 130, 45, 35, 2),
            ],
        )

    def test_only_commercial_has_no_online_price(self):
        self.assertEqual(Service.objects.get(has_online_price=False).slug, "commercial-cleaning")

    def test_only_house_cleaning_can_auto_confirm(self):
        self.assertEqual(Service.objects.get(can_auto_confirm=True).slug, "house-cleaning")

    def test_extras_and_discounts(self):
        self.assertEqual(
            list(Extra.objects.values_list("name", "price", "per_bedroom")),
            [("Oven", 55, False), ("Inside windows", 15, True), ("Fridge", 30, False)],
        )
        self.assertEqual(
            list(Frequency.objects.values_list("name", "discount_percent")),
            [("Once", 0), ("Weekly", 15), ("Fortnightly", 10), ("Monthly", 5)],
        )

    def test_suburbs_and_time_slots(self):
        self.assertEqual(Suburb.objects.count(), 17)
        self.assertEqual(
            [str(slot) for slot in TimeSlot.objects.all()],
            ["7 am to 10 am", "10 am to 1 pm", "1 pm to 4 pm"],
        )

    def test_settings(self):
        settings_row = BusinessSettings.objects.get()
        self.assertEqual(settings_row.teams, 1)
        self.assertFalse(settings_row.auto_confirm)
        self.assertEqual(settings_row.whatsapp_url("Hi"), "https://wa.me/61411596701?text=Hi")
        self.assertEqual(settings_row.call_url(), "tel:+61411596701")
        self.assertEqual(settings_row.email, "nepaxis.cleaning@gmail.com")
        self.assertEqual(settings_row.abn, "")

    def test_no_made_up_customers(self):
        self.assertFalse(Customer.objects.exists())
        self.assertFalse(Booking.objects.exists())


class ModelTests(TestCase):
    def test_booking_number_is_unique_and_never_changes(self):
        first, second = make_booking(), make_booking()
        number = first.number
        self.assertEqual(number, f"NA-{1000 + first.pk}")
        self.assertNotEqual(number, second.number)
        first.refresh_from_db()
        first.save()
        first.refresh_from_db()
        self.assertEqual(first.number, number)

    def test_new_booking_waits_for_the_owner(self):
        self.assertEqual(make_booking().status, Booking.Status.NEW)

    def test_customer_details_are_normalised(self):
        customer = Customer.objects.create(name="Test Person", phone="0400 000 000", email="Test@Example.COM")
        customer.refresh_from_db()
        self.assertEqual(customer.phone, "0400 000 000")
        self.assertEqual(customer.phone_normalised, "+61400000000")
        self.assertEqual(customer.email, "test@example.com")

    def test_only_one_settings_row(self):
        BusinessSettings(teams=5).save()
        self.assertEqual(BusinessSettings.objects.get().teams, 5)
        self.assertEqual(BusinessSettings.load().pk, 1)

    def test_things_in_use_cannot_be_deleted(self):
        booking = make_booking(frequency=Frequency.objects.get(name="Weekly"))
        oven = Extra.objects.get(name="Oven")
        BookingExtra.objects.create(booking=booking, extra=oven)
        for item in [booking.service, booking.slot, booking.customer, booking.frequency, oven]:
            with self.subTest(item=item), self.assertRaises(ProtectedError):
                item.delete()

    def test_discount_is_for_house_cleaning_only(self):
        weekly = Frequency.objects.get(name="Weekly")
        make_booking(frequency=weekly).full_clean()
        lease = Service.objects.get(slug="end-of-lease-cleaning")
        with self.assertRaises(ValidationError):
            make_booking(service=lease, frequency=weekly).full_clean()

    def test_auto_confirm_is_for_house_cleaning_only(self):
        service = Service.objects.get(slug="end-of-lease-cleaning")
        service.can_auto_confirm = True
        with self.assertRaises(ValidationError):
            service.full_clean()

    def test_time_slot_must_end_after_it_starts(self):
        with self.assertRaises(ValidationError):
            TimeSlot(start_time=time(12), end_time=time(9)).full_clean()
        with self.assertRaises(IntegrityError), transaction.atomic():
            TimeSlot.objects.create(start_time=time(12), end_time=time(9))

    def test_old_booking_keeps_its_price(self):
        booking = make_booking(
            price_breakdown=[{"label": "House cleaning, base", "amount": "70.00"}], total=Decimal("70.00")
        )
        Service.objects.filter(pk=booking.service_id).update(base_price=999)
        booking.refresh_from_db()
        self.assertEqual(booking.total, Decimal("70.00"))
        self.assertEqual(booking.price_breakdown[0]["amount"], "70.00")


class AdminTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.owner = get_user_model().objects.create_superuser("owner", password="test-only")

    def setUp(self):
        self.client.force_login(self.owner)

    def test_every_page_opens(self):
        DayOff.objects.create(date=date(2030, 12, 25), reason="Christmas")
        booking = make_booking(price_breakdown=[{"label": "Oven", "amount": "65.00"}])
        EmailLog.objects.create(booking=booking, kind=EmailLog.Kind.RECEIVED, recipient="test@example.com")
        for model in apps.get_app_config("bookings").get_models():
            if model in (BookingExtra, RequestCount):
                continue  # Edited inside a booking, or not in the admin at all.
            name = model._meta.model_name
            with self.subTest(model=name):
                list_page = self.client.get(reverse(f"admin:bookings_{name}_changelist"), follow=True)
                self.assertEqual(list_page.status_code, 200)
                page = self.client.get(reverse(f"admin:bookings_{name}_change", args=[model.objects.first().pk]))
                self.assertEqual(page.status_code, 200)
                add_page = self.client.get(reverse(f"admin:bookings_{name}_add"))
                self.assertEqual(add_page.status_code, 403 if model in (BusinessSettings, EmailLog) else 200)

    def test_booking_page_shows_the_price_breakdown(self):
        booking = make_booking(price_breakdown=[{"label": "Oven", "amount": "65.00"}])
        page = self.client.get(reverse("admin:bookings_booking_change", args=[booking.pk]))
        self.assertContains(page, "Oven: $65.00")

    def test_only_staff_can_open_it(self):
        url = reverse("admin:bookings_booking_changelist")
        self.client.logout()
        self.assertEqual(self.client.get(url).status_code, 302)
        self.client.force_login(get_user_model().objects.create_user("visitor", password="test-only"))
        self.assertEqual(self.client.get(url).status_code, 302)

    def test_owner_can_add_a_booking_with_an_extra(self):
        customer = Customer.objects.create(name="Test Person", phone="0400 000 000")
        response = self.client.post(
            reverse("admin:bookings_booking_add"),
            {
                "status": "new",
                "customer": customer.pk,
                "service": Service.objects.get(slug="house-cleaning").pk,
                "bedrooms": 2,
                "bathrooms": 1,
                "date": "2030-01-15",
                "slot": TimeSlot.objects.first().pk,
                "suburb": "Newtown",
                "total": "230",
                "bookingextra_set-TOTAL_FORMS": 1,
                "bookingextra_set-INITIAL_FORMS": 0,
                "bookingextra_set-0-extra": Extra.objects.get(name="Oven").pk,
            },
        )
        self.assertEqual(response.status_code, 302)
        booking = Booking.objects.get()
        self.assertTrue(booking.number.startswith("NA-"))
        self.assertEqual([extra.name for extra in booking.extras.all()], ["Oven"])

    def test_search_finds_a_booking_by_number_name_and_phone(self):
        booking = make_booking()
        url = reverse("admin:bookings_booking_changelist")
        link = reverse("admin:bookings_booking_change", args=[booking.pk])
        for text in [booking.number, "Test Person", "+61400000000"]:
            with self.subTest(text=text):
                self.assertContains(self.client.get(url, {"q": text}), link)
        self.assertNotContains(self.client.get(url, {"q": "nobody"}), link)

    def test_confirm_and_decline_change_new_bookings_only(self):
        for action, expected in [("confirm_bookings", "confirmed"), ("decline_bookings", "declined")]:
            with self.subTest(action=action):
                waiting, cancelled = make_booking(), make_booking(status=Booking.Status.CANCELLED)
                self.client.post(
                    reverse("admin:bookings_booking_changelist"),
                    {"action": action, "_selected_action": [waiting.pk, cancelled.pk]},
                )
                waiting.refresh_from_db()
                cancelled.refresh_from_db()
                self.assertEqual(waiting.status, expected)
                self.assertEqual(cancelled.status, Booking.Status.CANCELLED)
