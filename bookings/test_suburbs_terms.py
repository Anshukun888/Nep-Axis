"""The suburb suggestions, and the terms a customer accepts."""

import re

from django.core import mail
from django.urls import reverse

from website.models import CleaningType

from .legal import TERMS_DATE
from .models import Booking, Service, Suburb
from .suburb_list import sydney_suburbs, tidy_suburb
from .test_booking import BookingTestCase


class SuburbListTests(BookingTestCase):
    def rows(self):
        return self.client.get(reverse("suburb_list")).json()["suburbs"]

    def test_the_regular_run_comes_first_and_every_suburb_once(self):
        rows = self.rows()
        ours = list(Suburb.objects.filter(active=True).order_by("name").values_list("name", flat=True))
        self.assertEqual([row["name"] for row in rows if row["ours"]], ours)
        self.assertEqual([row["name"] for row in rows[: len(ours)]], ours)
        names = [row["name"].casefold() for row in rows]
        self.assertEqual(len(names), len(set(names)))
        self.assertGreater(len(names), 600)

    def test_letter_a_shows_many_suburbs(self):
        names = [row["name"] for row in self.rows() if row["name"].startswith("A")]
        self.assertLessEqual({"Auburn", "Ashfield", "Alexandria", "Annandale", "Artarmon"}, set(names))

    def test_every_suburb_we_clean_in_has_a_postcode(self):
        self.assertEqual([row["name"] for row in self.rows() if row["ours"] and not row["postcode"]], [])
        for code in sydney_suburbs().values():
            self.assertRegex(code, r"^2\d{3}$")

    def test_a_suburb_switched_off_is_not_on_the_regular_run(self):
        Suburb.objects.filter(name="Newtown").update(active=False)
        self.assertEqual([row["ours"] for row in self.rows() if row["name"] == "Newtown"], [False])

    def test_a_suburb_the_owner_adds_shows_without_a_postcode(self):
        Suburb.objects.create(name="Testville", slug="testville")
        self.assertIn({"name": "Testville", "postcode": "", "ours": True}, self.rows())

    def test_spelling_is_tidied_but_other_words_stay(self):
        self.assertEqual(tidy_suburb("  surry   hills "), "Surry Hills")
        self.assertEqual(tidy_suburb("my own words"), "my own words")
        self.send(suburb="ashfield")
        self.assertEqual(Booking.objects.get().suburb, "Ashfield")

    def test_both_forms_know_the_list(self):
        self.assertContains(self.client.get(reverse("home")), f'data-suburbs="{reverse("suburb_list")}"')


class TermsTests(BookingTestCase):
    def test_the_box_must_be_ticked(self):
        page = self.send(accept_terms="")
        self.assertContains(page, "Tick this box to accept the terms", status_code=400)
        self.assertFalse(Booking.objects.exists())

    def test_the_box_is_not_ticked_for_the_customer(self):
        box = re.search(r'<input type="checkbox" name="accept_terms"[^>]*>', self.client.get(reverse("home")).content.decode())
        self.assertNotIn("checked", box[0])

    def test_the_booking_keeps_the_date_of_the_terms(self):
        self.send()
        self.assertEqual(Booking.objects.get().accepted_terms, TERMS_DATE)
        self.assertContains(self.client.get(reverse("terms")), f"Last updated {TERMS_DATE.day} {TERMS_DATE:%B %Y}")

    def test_customer_emails_link_to_the_terms(self):
        with self.captureOnCommitCallbacks(execute=True):
            self.send()
        message = next(m for m in mail.outbox if m.to == ["test@example.com"])
        for body in [message.body, message.alternatives[0][0]]:
            self.assertIn(reverse("terms"), body)

    def test_terms_links_lead_somewhere(self):
        for name in ["terms", "privacy"]:
            html = self.client.get(reverse(name)).content.decode()
            ids = set(re.findall(r'id="([^"]+)"', html))
            self.assertEqual(set(re.findall(r'href="#([^"]+)"', html)) - ids, set(), name)


class HonestTextTests(BookingTestCase):
    def test_end_of_lease_does_not_promise_windows_or_an_inspection(self):
        lease = Service.objects.get(slug="end-of-lease-cleaning")
        for words in [lease.description, lease.about, CleaningType.objects.get(slug=lease.slug).description]:
            self.assertNotIn("windows", words)
            self.assertNotIn("ready for", words)

    def test_prices_go_up_with_the_size(self):
        for item in CleaningType.objects.filter(active=True):
            small, average, large = item.prices
            self.assertTrue(0 < small <= average <= large, item.name)
